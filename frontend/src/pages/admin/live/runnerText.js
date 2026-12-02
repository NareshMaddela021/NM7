// Plain words for Admin -> Code runner (Code Playground step B). Kept apart from the page so they are easy to test.

export const STATE_TEXT = {
  ready: 'On: people can run C, C++, Java, Go and Node',
  off: 'Off: the runner is set up, but people can’t run code yet',
  not_set_up: 'Not set up yet: RUNNER_URL and RUNNER_SECRET are missing in Render',
};

export const KIND_TEXT = {
  compile_error: 'Didn’t compile', runtime_error: 'Stopped with an error', time_limit: 'Took too long (10 s)',
  memory_limit: 'Used too much memory (256 MB)', output_limit: 'Printed too much', queue_full: 'Queue full (busy)',
  timeout: 'Runner timed out', auth: 'Runner refused our signature', unreachable: 'Runner not reachable', sandbox: 'Sandbox failed on the runner',
  busy: 'Runner busy', bad_answer: 'Runner gave a bad answer', not_set_up: 'Not set up',
};

/** "Program errors" are the person's code (normal); "runner errors" are ours. */
export const errorLabel = (e) => `${KIND_TEXT[e.kind] || e.kind.replace(/_/g, ' ')}${e.status === 'done' ? '' : ' (runner)'}`;

export const msText = (ms) => (ms == null ? '—' : ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`);

export function costText(cost) {
  if (!cost?.set) return 'Not set: add RUNNER_MONTHLY_COST (the server’s monthly bill) in Render to see it here';
  const per = cost.perRun == null ? '' : ` · about ${cost.currency} ${cost.perRun < 0.01 ? cost.perRun.toFixed(4) : cost.perRun.toFixed(2)} a run at this month’s pace`;
  return `${cost.currency} ${cost.monthly.toFixed(2)} a month (fixed server price)${per}`;
}
