const BOOLEAN_PREFIX_PATTERN = /^_*(is|has|should|can)([A-Z0-9_]|$)|^_*(IS|HAS|SHOULD|CAN)_/;
const COMPARISON_OPERATORS = new Set([
  "===",
  "!==",
  "==",
  "!=",
  "<",
  ">",
  "<=",
  ">=",
  "in",
  "instanceof",
]);
const TYPE_DECLARATION_MESSAGE = "Declare types, interfaces and enums in the types folder";

function hasBooleanAnnotation(identifier) {
  return identifier.typeAnnotation?.typeAnnotation?.type === "TSBooleanKeyword";
}

function isBooleanExpression(expression) {
  if (!expression) {
    return false;
  }
  if (expression.type === "Literal") {
    return typeof expression.value === "boolean";
  }
  if (expression.type === "UnaryExpression") {
    return expression.operator === "!";
  }
  if (expression.type === "BinaryExpression") {
    return COMPARISON_OPERATORS.has(expression.operator);
  }
  return (
    expression.type === "CallExpression" &&
    expression.callee.type === "Identifier" &&
    expression.callee.name === "Boolean"
  );
}

function reportIfMisnamed(context, node, name) {
  if (BOOLEAN_PREFIX_PATTERN.test(name)) {
    return;
  }
  context.report({
    node,
    message: `Boolean "${name}" must start with is, has, should or can`,
  });
}

function checkParameter(context, parameter) {
  if (parameter.type === "Identifier" && hasBooleanAnnotation(parameter)) {
    reportIfMisnamed(context, parameter, parameter.name);
    return;
  }
  if (
    parameter.type === "AssignmentPattern" &&
    parameter.left.type === "Identifier" &&
    isBooleanExpression(parameter.right)
  ) {
    reportIfMisnamed(context, parameter.left, parameter.left.name);
  }
}

const typesOnlyInTypesFolder = {
  meta: { type: "problem", schema: [] },
  create(context) {
    const report = (node) => context.report({ node, message: TYPE_DECLARATION_MESSAGE });
    return {
      TSInterfaceDeclaration: report,
      TSTypeAliasDeclaration: report,
      TSEnumDeclaration: report,
    };
  },
};

const booleanNamePrefix = {
  meta: { type: "suggestion", schema: [] },
  create(context) {
    const checkFunction = (node) =>
      node.params.forEach((parameter) => checkParameter(context, parameter));
    return {
      VariableDeclarator(node) {
        if (node.id.type !== "Identifier") {
          return;
        }
        if (hasBooleanAnnotation(node.id) || isBooleanExpression(node.init)) {
          reportIfMisnamed(context, node.id, node.id.name);
        }
      },
      TSPropertySignature(node) {
        if (node.key.type === "Identifier" && hasBooleanAnnotation(node)) {
          reportIfMisnamed(context, node.key, node.key.name);
        }
      },
      PropertyDefinition(node) {
        if (node.key.type === "Identifier" && hasBooleanAnnotation(node)) {
          reportIfMisnamed(context, node.key, node.key.name);
        }
      },
      FunctionDeclaration: checkFunction,
      FunctionExpression: checkFunction,
      ArrowFunctionExpression: checkFunction,
    };
  },
};

export default {
  meta: { name: "owner-style" },
  rules: {
    "types-only-in-types-folder": typesOnlyInTypesFolder,
    "boolean-name-prefix": booleanNamePrefix,
  },
};
