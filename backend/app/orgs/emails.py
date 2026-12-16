"""Organization emails: coordinator invites, resume reminders and "needs changes" notes. Fixed templates: the only
free text is the coordinator's note, which is plain text, capped and HTML-escaped."""

from html import escape

from app.core.config import get_settings
from app.core.email import Email

STYLE = "font-family:Arial,sans-serif;font-size:15px;color:#111;line-height:1.5"
MISSING_TEXT = {
    "contact": "your email or phone number",
    "education": "your education",
    "skills": "your skills",
    "experience": "at least one job, internship or project",
}


def _button(url: str, label: str) -> str:
    return (
        f'<p><a href="{escape(url)}" style="background:#111;color:#fff;padding:10px 18px;border-radius:8px;'
        f'text-decoration:none;display:inline-block">{escape(label)}</a></p>'
    )


def staff_invite(to: str, org_name: str, role: str, token: str, inviter: str) -> Email:
    url = f"{get_settings().site_url}/org/invite/{token}"
    what = {
        "owner": "choose and pay for the plan, invite coordinators, manage groups, approve members and print",
        "coordinator": "manage groups, approve members, send reminders and print",
        "reviewer": "read and comment on your assigned students among",
    }.get(role, "view and print")
    text = (
        f"Hello,\n\n{inviter} invited you to help run resume drives for {org_name} on Nm7.\n"
        f"As a {role} you can {what} your organization's shared resumes.\n\n"
        f"Accept the invite (sign in or create a free account with this email address, {to}):\n{url}\n\n"
        "The link works once and expires in 7 days.\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hello,</p><p>{escape(inviter)} invited you to help run resume drives for '
        f"<b>{escape(org_name)}</b> on Nm7. As a {escape(role)} you can {escape(what)} your organization’s shared "
        f"resumes.</p>{_button(url, 'Accept the invite')}"
        f'<p style="color:#666">Sign in or create a free account with this email address ({escape(to)}). '
        "The link works once and expires in 7 days.</p></div>"
    )
    return Email(to, to, f"You’re invited to {org_name} on Nm7", text, html)


def _stop(url: str) -> str:
    return f'<p style="color:#888;font-size:12px"><a href="{escape(url)}">Stop reminders from this group</a></p></div>'


def _missing_lines(missing: list[str]) -> list[str]:
    return [MISSING_TEXT.get(m, m) for m in missing]


def reminder(to: str, name: str, org_name: str, group_name: str, missing: list[str], note: str, stop_url: str) -> Email:
    s = get_settings()
    builder = f"{s.site_url}/builder"
    lines = _missing_lines(missing)
    todo = ("Still missing: " + ", ".join(lines) + ".") if lines else "Please check it’s up to date."
    text = (
        f"Hi {name},\n\n{org_name} ({group_name}) is waiting for your resume on Nm7. {todo}\n\n"
        + (f"Note from {org_name}: {note}\n\n" if note else "")
        + f"Open your resume: {builder}\n\nStop reminders from this group: {stop_url}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(name)},</p><p><b>{escape(org_name)}</b> ({escape(group_name)}) is '
        f"waiting for your resume on Nm7.</p>"
        + (
            f"<p>Still missing:</p><ul>{''.join(f'<li>{escape(x)}</li>' for x in lines)}</ul>"
            if lines
            else f"<p>{todo}</p>"
        )
        + (
            f'<p style="white-space:pre-wrap;border-left:3px solid #ddd;padding-left:10px">'
            f"Note from {escape(org_name)}: {escape(note)}</p>"
            if note
            else ""
        )
        + _button(builder, "Open my resume")
        + _stop(stop_url)
    )
    return Email(to, name, f"Reminder from {org_name}: finish your resume", text, html)


def readiness_reminder(to: str, name: str, org_name: str, has_plan: bool, stop_url: str) -> Email:
    """Plan C (C3): a kind nudge back to practice. No scores, no reasons and no free text from staff: only a link to
    the student's plan (on Home) or to Daily practice."""
    s = get_settings()
    url = f"{s.site_url}/me" if has_plan else f"{s.site_url}/me/practice/daily"
    label = "Open my plan" if has_plan else "Open Daily practice"
    first = (name or "").split(" ")[0] or "there"
    what = (
        f"{org_name} made a 14-day practice plan for you. Each day has one short task and the Daily practice set."
        if has_plan
        else "Today's Daily practice set takes about 15 minutes: five short questions across aptitude, SQL and coding."
    )
    text = (
        f"Hi {first},\n\n{org_name} is cheering you on for placements. A little practice on Nm7 each day adds up, "
        f"and it is never too late to pick it up again.\n\n{what}\n\n{label}: {url}\n\n"
        f"Stop reminders from this group: {stop_url}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(first)},</p><p><b>{escape(org_name)}</b> is cheering you on for '
        "placements. A little practice on Nm7 each day adds up, and it is never too late to pick it up again.</p>"
        f"<p>{escape(what)}</p>" + _button(url, label) + _stop(stop_url)
    )
    return Email(to, name or to, f"{org_name}: a little practice today?", text, html)


def course_assigned(
    to: str, name: str, org_name: str, course: str, deadline: str, weekly: bool, stop_url: str
) -> Email:
    """PR L4: the college gave the student's group an nm7 course with a deadline. Fixed words, no free text from staff;
    the link opens the course (it is also on the student's Home)."""
    s = get_settings()
    url = f"{s.site_url}/me"
    first = (name or "").split(" ")[0] or "there"
    when = f"Finish it by {deadline}."
    more = " Its chapters open week by week, so take them one at a time." if weekly else ""
    text = (
        f"Hi {first},\n\n{org_name} added the {course} course on Nm7 for your group. {when}{more}\n\n"
        f"Your progress and the deadline are on your Home.\n\nOpen my Home: {url}\n\n"
        f"Stop reminders from this group: {stop_url}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(first)},</p><p><b>{escape(org_name)}</b> added the '
        f"<b>{escape(course)}</b> course on Nm7 for your group. {escape(when)}{escape(more)}</p>"
        "<p>Your progress and the deadline are on your Home.</p>" + _button(url, "Open my Home") + _stop(stop_url)
    )
    return Email(to, name or to, f"{org_name}: the {course} course, by {deadline}", text, html)


def readiness_weekly(to: str, name: str, org_name: str, lines: list[str], url: str) -> Email:
    """Plan C (C5): the Monday readiness email to a college's Owner and coordinators who see every group. Counts,
    changes, top departments and the names (no scores) of top performers; no student's own numbers."""
    first = (name or "").split(" ")[0] or "there"
    note = (
        "Counts only students who joined and agreed to share with your college. nm7 activity data, not official "
        "placement figures."
    )
    off = "You get this as your college's Owner or coordinator. Turn it off on the Dashboard, in Reports and exports."
    text = (
        f"Hi {first},\n\nPlacement readiness at {org_name} this week:\n\n"
        + "\n".join(f"- {line}" for line in lines)
        + f"\n\n{note}\n\nOpen the Dashboard: {url}\n\n{off}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(first)},</p><p>Placement readiness at <b>{escape(org_name)}</b> this '
        "week:</p><ul>"
        + "".join(f"<li>{escape(line)}</li>" for line in lines)
        + f'</ul><p style="font-size:13px;color:#555">{escape(note)}</p>'
        + _button(url, "Open the Dashboard")
        + f'<p style="font-size:12px;color:#777">{escape(off)}</p><p style="font-size:12px;color:#777">Nm7 · nm7.si</p>'
        "</div>"
    )
    return Email(to, name or to, f"{org_name}: placement readiness this week", text, html)


def needs_changes(to: str, name: str, org_name: str, group_name: str, note: str, stop_url: str) -> Email:
    builder = f"{get_settings().site_url}/builder"
    text = (
        f"Hi {name},\n\n{org_name} ({group_name}) looked at your resume and asked for a few changes:\n\n{note}\n\n"
        f"Open your resume: {builder}\n\nStop reminders from this group: {stop_url}\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(name)},</p><p><b>{escape(org_name)}</b> ({escape(group_name)}) looked at '
        f"your resume and asked for a few changes:</p>"
        f'<p style="white-space:pre-wrap;border-left:3px solid #ddd;padding-left:10px">{escape(note)}</p>'
        + _button(builder, "Open my resume")
        + _stop(stop_url)
    )
    return Email(to, name, f"{org_name} asked for changes to your resume", text, html)


def kiosk_code(to: str, code: str, org_name: str, group_name: str) -> Email:
    text = (
        f"Your Nm7 code is {code}\n\nType it on the kiosk screen at {org_name} ({group_name}) to sign in. "
        "It works for 10 minutes.\n\nIf you're not at this event, ignore this email.\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Your Nm7 code is</p><p style="font-size:28px;font-weight:bold;letter-spacing:4px">'
        f"{code}</p><p>Type it on the kiosk screen at <b>{escape(org_name)}</b> ({escape(group_name)}) to sign in. "
        'It works for 10 minutes.</p><p style="color:#666">If you’re not at this event, ignore this email.</p></div>'
    )
    return Email(to, to, f"{code} is your Nm7 kiosk code", text, html)


def kiosk_continue(to: str, name: str, url: str, org_name: str) -> Email:
    text = (
        f"Hi {name},\n\nKeep working on the resume you started at {org_name}'s kiosk. Open this link on your phone "
        f"(it works once, for 24 hours):\n{url}\n\nLater you can sign in at nm7.si with this email — use "
        "“Forgot password” once to set a password.\n\nNm7 · nm7.si"
    )
    html = (
        f'<div style="{STYLE}"><p>Hi {escape(name)},</p><p>Keep working on the resume you started at '
        f"<b>{escape(org_name)}</b>’s kiosk.</p>{_button(url, 'Continue on this phone')}"
        '<p style="color:#666">The link works once, for 24 hours. Later you can sign in at nm7.si with this email — '
        "use “Forgot password” once to set a password.</p></div>"
    )
    return Email(to, name, "Continue your resume on Nm7", text, html)
