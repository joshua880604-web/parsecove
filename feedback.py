"""Public feedback drafts use build-time page metadata, never browser input state."""
import html
from urllib.parse import quote, urlencode, urlsplit

EMAIL = 'joshua880604@gmail.com'
EMAIL_LINK = 'mailto:' + EMAIL + '?subject=ParseCove%20feedback'
ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l-3 3V11.5a10 10 0 0 1 20 0Z" transform="translate(1 -1) scale(.9)"/><path d="M8 10h8M8 14h5"/></svg>'
EXTERNAL_ICON = '<svg class="feedback-arrow" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3h7v7M21 3 10 14M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5"/></svg>'


def feedback_link(location):
    label = ICON + '<span>Feedback</span>' if location == 'header' else 'Feedback'
    return '<a class="feedback-trigger feedback-' + location + '" href="' + EMAIL_LINK + '" data-feedback-open aria-label="Send feedback by email">' + label + '</a>'


def feedback_message(kind, title, url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'parsecove.com' or parsed.query or parsed.fragment:
        raise ValueError('Feedback context must be a public canonical page URL')
    context = 'Page: ' + title + '\n' + url + '\n\n'
    privacy = 'Please use a small, made-up example. Do not include private data, tokens or original files.\n\n'
    if kind == 'bug':
        body = context + privacy + 'What happened?\n\n\nWhat did you expect?\n\n\nSteps to reproduce:\n1. \n\nBrowser and device (optional):\n\n'
        prefix = '[ParseCove problem] '
    elif kind == 'feature':
        body = context + privacy + 'What are you trying to do?\n\n\nWhat would help?\n\n\nExample of the desired result (optional):\n\n'
        prefix = '[ParseCove suggestion] '
    elif kind == 'general':
        body = context + privacy + 'My feedback:\n\n'
        prefix = '[ParseCove feedback] '
    else:
        raise ValueError('Unknown feedback kind')
    return prefix + title, body.replace('\n', '\r\n')


def feedback_draft(kind, title, url):
    subject, body = feedback_message(kind, title, url)
    return 'mailto:' + EMAIL + '?' + urlencode({'subject': subject, 'body': body}, quote_via=quote)


def gmail_draft(title, url):
    subject, body = feedback_message('general', title, url)
    return 'https://mail.google.com/mail/?' + urlencode({'view': 'cm', 'fs': '1', 'to': EMAIL, 'su': subject, 'body': body}, quote_via=quote)


def feedback_dialog(title, url):
    subject, body = feedback_message('general', title, url)
    template = html.escape('To: ' + EMAIL + '\r\nSubject: ' + subject + '\r\n\r\n' + body)
    def choice(kind, label, note):
        href = html.escape(feedback_draft(kind, title, url), quote=True)
        return '<a class="feedback-choice" data-feedback-kind="' + kind + '" href="' + href + '"><span class="feedback-choice-label">' + label + '</span><span>' + note + '</span><span class="sr-only">Opens a draft in your email app.</span></a>'
    return '''<dialog id="feedback-dialog" class="feedback-dialog" aria-labelledby="feedback-heading" aria-describedby="feedback-notice">
<div class="feedback-head"><div><h2 id="feedback-heading">Help improve ParseCove</h2><p>Found a problem or missing a feature?</p></div><button type="button" id="feedback-close" class="icon-button" aria-label="Close feedback">×</button></div>
<p id="feedback-notice">Choose a topic to open an email draft. Review and send it in your email app.</p>
<div class="feedback-recipient"><span>To: <a id="feedback-email" href="''' + EMAIL_LINK + '''">''' + EMAIL + '''</a></span><button type="button" class="button small feedback-copy" id="feedback-copy-email" hidden>Copy email</button></div>
<div class="feedback-context"><span>ABOUT THIS PAGE</span><strong>''' + html.escape(title) + '''</strong><code>''' + html.escape(url) + '''</code></div>
<div class="feedback-choices">''' + choice('bug', 'Report a problem', 'Describe what happened and what you expected.') + choice('feature', 'Suggest a feature', 'Tell us about the task you want to complete.') + '''</div>
<p class="feedback-privacy">Only the public page name and URL are prefilled. Tool inputs, results and files are not included. You choose what to add.</p>
<p class="feedback-fallback">No email app? Use Gmail below, or copy the email address above.</p>
<a class="feedback-gmail" href="''' + html.escape(gmail_draft(title, url), quote=True) + '''" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Open a Gmail draft ''' + EXTERNAL_ICON + '''<span class="sr-only"> (opens a new tab)</span></a>
<details class="feedback-copy-details" id="feedback-copy-details"><summary>Copy a feedback template</summary><p>Paste this template into your email app, then add your feedback and send it there.</p><label class="sr-only" for="feedback-template">Feedback email template</label><textarea id="feedback-template" class="mono" rows="6" readonly spellcheck="false">''' + template + '''</textarea><button type="button" class="button small feedback-copy" id="feedback-copy-template" hidden>Copy template</button></details>
<p id="feedback-copy-status" role="status" aria-live="polite" aria-atomic="true"></p>
</dialog>'''
