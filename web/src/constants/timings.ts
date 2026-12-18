export const TIMINGS = {
  holdThresholdMs: 280,
  liveTypeMs: 2800,
  liveTickMs: 36,
  cleanMs: 750,
  transcribeMs: 900,
  formatMs: 950,
  doneHoldMs: 950,
  noSpeechHoldMs: 900,
  pasteCharMs: 22,
  minPasteMs: 320,
  previewPauseMs: 1200,
  autoAdvancePauseMs: 250,
  initialDelayMs: 300,
  copyFeedbackMs: 1800,
  settingsDwellMs: 1800,
  settingsIntroMs: 900,
} as const;

export const ANIMATION = {
  barCount: 5,
  waveformMaxBars: 5,
  defaultIconSize: 20,
} as const;

export const STAGE_TIMINGS = {
  pipelineStart: 400,
  pipelineKeyLead: 260,
  pipelineListenPause: 300,
  pipelineCleanPad: 420,
  pipelineTranscribePad: 640,
  pipelineFormatPad: 480,
  pipelinePasteInterval: 22,
  pipelineDonePad: 1500,
  pipelineLoopPad: 350,
  settingsTogglePause: 520,
  settingsTabExtra: 300,
  settingsPipelinePause: 900,
  settingsTogglePauseShort: 560,
  settingsEndDwell: 200,
  settingsLoopPad: 300,
} as const;
