// Round Q contract: a job's `title` is the title as posted (search uses all of it); `displayTitle` (also sent as
// `display_title`) is the clean one to show ("Data Engineer Bengaluru" -> "Data Engineer"). Every place that shows
// a job's title uses this, so a job without a clean title still shows its own.
export function jobTitle(job) {
  if (!job) return '';
  return job.displayTitle || job.display_title || job.title || '';
}
