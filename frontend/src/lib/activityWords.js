// Activity and audit logs in plain words (Batch E item 48): "Invite sent" instead of "hire.invite", "Drive day
// created" instead of "drive_create". Known codes have their own words; any other code is turned into readable words
// ("auto_apply.pause" -> "Auto apply paused"). Imported only by lazy pages (company, org, admin), never the entry.

const WORDS = {
  'hire.invite': 'Invite sent', 'hire.shortlist': 'Shortlist made', 'hire.bulk': 'Many people invited',
  'hire.bulk_csv': 'People invited from a CSV file', 'hire.bulk_status': 'Status changed for many people',
  'hire.available': 'Marked as ready to join', 'hire.offer_withdraw': 'Offer withdrawn', 'hire.slots': 'Interview times set',
  'hire.slot_book': 'Interview time booked', 'hire.slot_cancel': 'Interview time cancelled',
  'hire.skill_check_start': 'Skill check started', 'hire.skill_check_done': 'Skill check finished', 'hire.walkin_checkin': 'Walk-in checked in',
  hire_filter: 'Hiring filter changed',
  drive_create: 'Drive day created', drive_update: 'Drive day changed', drive_delete: 'Drive day deleted',
  drive_slot: 'Drive time slot added', drive_slot_delete: 'Drive time slot removed', drive_assign: 'Students given drive times',
  drive_mark: 'Drive attendance marked',
  sprint_create: 'Drive prep sprint made', sprint_update: 'Drive prep sprint changed', sprint_delete: 'Drive prep sprint deleted',
  readiness_remind: 'Practice reminder emailed', readiness_plan: 'Catch-up plan given', readiness_plan_stop: 'Catch-up plan stopped',
  readiness_report: 'Readiness report downloaded', readiness_export: 'Readiness CSV downloaded', readiness_stats_export: 'Readiness numbers CSV downloaded',
  readiness_weekly_email: 'Monday readiness email turned on or off',
  hiring_drive_invite: 'Company invited to a hiring drive', hiring_drive_share: 'Opted-in students shared with the company',
  hiring_drive_round: 'Hiring drive round scheduled (email)', hiring_drive_cancel: 'Hiring drive cancelled',
  hiring_drive_signin: 'Company signed in to a hiring drive', hiring_drive_post: 'Company posted a hiring drive',
  hiring_drive_list: 'Company opened the opted-in list', hiring_drive_view: 'Company viewed a student',
  hiring_drive_stage: 'Company changed a student’s stage', hiring_drive_offer: 'Company made an offer',
  hiring_drive_opt_in: 'Student opted in to a hiring drive', hiring_drive_withdraw: 'Student withdrew from a hiring drive',
  test_hall_create: 'Test hall test made', test_hall_publish: 'Test hall test published and emailed', test_hall_extra_time: 'Extra time given in a test',
  test_hall_export: 'Test results downloaded', test_hall_share: 'Test scores shared or unshared',
  'job.create': 'Job posted', 'job.edit': 'Job changed', 'job.delete': 'Job deleted', 'job.apply': 'Applied to a job',
  'job.withdraw': 'Application withdrawn', 'job.application_status': 'Application status changed',
  'job.applications_viewed': 'Applications viewed', 'job.import': 'Jobs imported', 'job.review': 'Job reviewed',
  'job.link_closed': 'Job link closed',
  'company.signup': 'Company signed up', 'company.edit': 'Details changed', 'company.page': 'Company page updated',
  'company.job_edit': 'Job changed', 'company.team_role': 'Team role changed', 'company.team_remove': 'Team admin removed',
  'company.request_change': 'Change of details requested', 'company.applicant_open': 'Applicant opened',
  'company.applicants_viewed': 'Applicants viewed', 'company.pool': 'Talent pool changed',
  'company.device_signed_out': 'Device signed out', 'company.unusual_login': 'Unusual sign-in',
  'company.hire_features': 'Hiring features changed',
  'company.company_type': 'Company type changed',
  org_create: 'Organization created', group_create: 'Group created', group_update: 'Group changed',
  college_domains: 'College email domains changed', college_code_rotate: 'New college code made', college_join_group: 'College join group changed',
  college_verify: 'Student verified for the college', college_request_approve: 'College request approved', college_request_reject: 'College request rejected',
  member_update: 'Member changed', member_leave: 'Member left', export_csv: 'CSV file downloaded',
  print_bulk: 'Resumes printed in bulk', placement_export: 'Placement report downloaded', kiosk_create: 'Kiosk created', kiosk_revoke: 'Kiosk turned off',
  kiosk_print: 'Resume printed at a kiosk', kiosk_session: 'Kiosk session started',
  owner_transfer_start: 'Owner change started', owner_transfer_done: 'Owner changed',
  recruiter_invite: 'Recruiter invite sent', recruiter_login: 'Recruiter signed in', recruiter_download: 'Resume downloaded',
  recruiter_view: 'Resume viewed', recruiter_feedback: 'Recruiter feedback given',
  practice_view: 'Student practice viewed', practice_export: 'Student practice CSV downloaded',
  college_contest_create: 'College contest created', college_contest_publish: 'College contest published', college_contest_export: 'College contest results downloaded',
  'admin.login': 'Admin signed in', 'admin.login_failed': 'Admin sign-in failed', 'admin.created': 'Admin added',
  'admin.password_reset': 'Admin password reset', 'auto_apply.cws_reviewer_created': 'Chrome Web Store reviewer account created',
  'auto_apply.cws_reviewer_password': 'Chrome Web Store reviewer password reset', 'auto_apply.cws_reviewer_password_shown': 'Chrome Web Store reviewer password shown',
  'auth.google_connected': 'Google sign-in connected',
  'auth.google_removed': 'Google sign-in removed', 'account.delete_requested': 'Account deletion asked for',
  'account.delete_undone': 'Account deletion undone', 'account.erased': 'Account erased',
  'account.role_switched': 'Role switched', 'account.roles_added': 'Role added',
};

const PAST = {
  create: 'created', created: 'created', update: 'changed', edit: 'changed', edited: 'changed', delete: 'deleted', deleted: 'deleted',
  add: 'added', remove: 'removed', open: 'opened', opened: 'opened', close: 'closed', book: 'booked', cancel: 'cancelled',
  invite: 'invited', approve: 'approved', reject: 'rejected', revoke: 'revoked', reset: 'reset', start: 'started', done: 'finished',
  assign: 'assigned', export: 'downloaded', login: 'signed in', mark: 'marked', review: 'reviewed', withdraw: 'withdrawn',
  pause: 'paused', resume: 'resumed', print: 'printed', set: 'set', submit: 'sent', send: 'sent', issued: 'issued', run: 'run',
  view: 'viewed', viewed: 'viewed', download: 'downloaded', extend: 'extended', check: 'checked', checked: 'checked',
};
const UPPER = new Set(['csv', 'ai', 'id', 'otp', 'pdf', 'ats', 'gst']);

const sentence = (ws) => {
  const s = ws.filter(Boolean).map((w) => (UPPER.has(w) ? w.toUpperCase() : w)).join(' ');
  return s.charAt(0).toUpperCase() + s.slice(1);
};

/** Plain words for an activity or audit code; unknown codes become readable words, never the raw code. */
export function actionWords(code) {
  if (!code) return '';
  if (WORDS[code]) return WORDS[code];
  const parts = String(code).split('.');
  const area = parts.length > 1 ? parts[0].split('_') : [];
  const rest = parts[parts.length - 1].split(/[_\s-]+/).filter(Boolean);
  const last = rest[rest.length - 1];
  if (last && PAST[last]) {
    const subject = [...area, ...rest.slice(0, -1)];
    return sentence([...subject, PAST[last]]);
  }
  return sentence(area.length && rest.join(' ') !== area.join(' ') ? [...area, ...rest] : rest);
}
