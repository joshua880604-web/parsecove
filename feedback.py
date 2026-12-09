"""Public feedback drafts use build-time page metadata, never browser input state."""
import html, json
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
        body = context + privacy + 'What happened?\n\n\nWhat did you expect?\n\n\nSteps to reproduce:\n1.\n\nBrowser and device (optional):\n\n'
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


def gmail_draft(title, url, kind='general'):
    subject, body = feedback_message(kind, title, url)
    return 'https://mail.google.com/mail/?' + urlencode({'view': 'cm', 'fs': '1', 'to': EMAIL, 'su': subject, 'body': body}, quote_via=quote)


def feedback_dialog(title, url):
    data = {}
    notes = {'bug': 'Describe what happened, what you expected and the steps to reproduce it.', 'feature': 'Describe your task, what would help and an example of the desired result.'}
    for kind in ['bug', 'feature']:
        subject, body = feedback_message(kind, title, url)
        data[kind] = {'email': feedback_draft(kind, title, url), 'gmail': gmail_draft(title, url, kind), 'template': 'To: ' + EMAIL + '\r\nSubject: ' + subject + '\r\n\r\n' + body, 'note': notes[kind]}
    payload = json.dumps(data, ensure_ascii=True).replace('<', r'\u003c')
    template = html.escape(data['bug']['template'])
    def choice(kind, label):
        selected = 'true' if kind == 'bug' else 'false'
        return '<button type="button" class="feedback-choice" data-feedback-kind="' + kind + '" aria-pressed="' + selected + '" disabled><span>' + label + '</span><svg class="feedback-selected" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg></button>'
    return '''<dialog id="feedback-dialog" class="feedback-dialog" aria-labelledby="feedback-heading" aria-describedby="feedback-notice">
<div class="feedback-head"><div><h2 id="feedback-heading">Help improve ParseCove</h2><p>Found a problem or missing a feature?</p></div><button type="button" id="feedback-close" class="icon-button" aria-label="Close feedback">×</button></div>
<p id="feedback-notice">Choose a feedback type, then open an email draft. Review and send it in your email app.</p>
<div class="feedback-recipient"><span>To: <a id="feedback-email" href="''' + EMAIL_LINK + '''">''' + EMAIL + '''</a></span><button type="button" class="button small feedback-copy" id="feedback-copy-email" hidden>Copy email</button></div>
<div class="feedback-context"><span>ABOUT THIS PAGE</span><strong>''' + html.escape(title) + '''</strong><code>''' + html.escape(url) + '''</code></div>
<p class="feedback-section-label" id="feedback-type-label">Feedback type</p>
<div class="feedback-choices" role="group" aria-labelledby="feedback-type-label">''' + choice('bug', 'Report a problem') + choice('feature', 'Suggest a feature') + '''</div>
<p id="feedback-kind-note">''' + notes['bug'] + '''</p>
<p class="feedback-section-label">Send with</p>
<div class="feedback-send-actions"><a class="button primary" id="feedback-email-draft" href="''' + html.escape(data['bug']['email'], quote=True) + '''">Open email app</a><a class="button feedback-gmail" href="''' + html.escape(data['bug']['gmail'], quote=True) + '''" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Open Gmail ''' + EXTERNAL_ICON + '''<span class="sr-only"> (opens a new tab)</span></a></div>
<p class="feedback-privacy">Only the public page name and URL are prefilled. Tool inputs, results and files are not included. You choose what to add.</p>
<details class="feedback-copy-details" id="feedback-copy-details"><summary>Copy a feedback template</summary><p>The template follows your selected feedback type. Paste it into your email app, then add your message and send it there.</p><label class="sr-only" for="feedback-template">Feedback email template</label><textarea id="feedback-template" class="mono" rows="6" readonly spellcheck="false">''' + template + '''</textarea><button type="button" class="button small feedback-copy" id="feedback-copy-template" hidden>Copy template</button></details>
<p id="feedback-copy-status" role="status" aria-live="polite" aria-atomic="true"></p>
</dialog><script type="application/json" id="feedback-page-data">''' + payload + '''</script>'''
