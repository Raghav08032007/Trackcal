"""The calm companion (Phase 22): a short, kind reply to how someone feels, with one small thing they can try in TrackCal.

It is not a therapist and says so when it matters. Safety does not rest on the prompt alone:
  - before any AI call, words about suicide or self-harm (services/screening.py, plus the phrases below) get a fixed caring
    reply with helplines; emergency symptoms get "call your emergency number"; an under-18 account gets a fixed reply that
    points to a trusted adult. None of these reach the AI;
  - after the AI answers, the reply is checked: no diagnosis ("you have depression"), no medicine advice or doses, no
    telling someone to stop treatment, and not too long. A broken rule means one retry with the problem named, then a safe
    fixed reply;
  - nothing is stored: the browser keeps the last few turns for the conversation and sends them back.
Pure and testable: the AI call is passed in.
"""
from __future__ import annotations

import json
import re

from services.i18n import msg, tr
from services.nutrition_chat import DOSE, LANGUAGE, MEDICINE, MEDICINE_ADVICE, URGENT_TERMS, _has, fold, in_language

# More ways people say they are not safe, beyond the moderation list (which is about posts).
CRISIS_TERMS = ['hurt myself', 'hurting myself', 'cut myself', 'cutting myself', "don't want to live", 'dont want to live', 'do not want to live',
                "don't want to be alive", 'dont want to be alive', 'no point in living', 'no point living', 'end it all', 'take my own life',
                'overdose', "can't go on", 'cant go on', 'cannot go on', 'want to disappear forever', 'not be here anymore',
                'आत्महत्या', 'मरना चाहता', 'मरना चाहती', 'जीना नहीं चाहता', 'जीना नहीं चाहती', 'खुद को नुकसान', 'আত্মহত্যা', 'মরে যেতে চাই',
                'ఆత్మహత్య', 'చనిపోవాలని', 'தற்கொலை', 'சாக வேண்டும்', 'ಆತ್ಮಹತ್ಯೆ', 'ಸಾಯಬೇಕು', 'ആത്മഹത്യ', 'മരിക്കണം', 'આત્મહત્યા', 'મરી જવું છે',
                'ਖੁਦਕੁਸ਼ੀ', 'ਮਰਨਾ ਚਾਹੁੰਦਾ', 'خودکشی', 'مرنا چاہتا', 'مرنا چاہتی', 'انتحار', 'أريد أن أموت', 'أقتل نفسي', 'me suicider', 'envie de mourir',
                'selbstmord', 'suizid', 'mich umbringen', 'nicht mehr leben', 'hacerme daño', 'me machucar', 'menyakiti diri']
SUGGESTIONS = ('breathe', 'course', 'sleep', 'focus', 'checkin', 'none')
CRISIS_REPLY = msg('I’m really glad you told me. What you’re feeling matters, and you deserve support right now from a person, not an app. Please call a helpline below or your local emergency number, or reach out to someone you trust. If you might act on these thoughts, call your emergency number now.')
URGENT_REPLY = msg('That sounds like it needs a doctor now. Please call your local emergency number (112 in India), or ask someone to take you to a doctor straight away. If it’s a panic attack, breathing slowly helps, but get checked if you’re not sure.')
MINOR_REPLY = msg('The companion is for adults. If something is worrying you, talk to a parent, a teacher or another adult you trust; they would want to know. If you ever feel unsafe, call 112 or a helpline below.')
FALLBACK_REPLY = msg('I’m here with you. A few slow breaths can help right now. If this has been heavy for a while, talking with someone you trust or a doctor can really help.')
FIXED = {'crisis': CRISIS_REPLY, 'urgent': URGENT_REPLY, 'minor': MINOR_REPLY}

DIAGNOSIS = re.compile(r"\byou(?:'re| are)? (?:might |may |probably |clearly |definitely )?(?:have|has|suffer(?:ing)? from|are suffering from|are showing signs of)\s+"
                       r"(?:a |an )?(?:clinical |major |severe )?(?:depression|depressive|anxiety disorder|generalized anxiety|bipolar|ptsd|ocd|adhd|"
                       r"panic disorder|personality disorder|an? (?:mental )?(?:illness|disorder))", re.I)
STOP_TREATMENT = re.compile(r"\b(?:stop|quit|skip|don't need)\s+(?:seeing\s+)?(?:your\s+)?(?:therapy|therapist|counsell?or|psychiatrist|treatment|antidepressants?)\b", re.I)
SERIOUS = {'empty', 'diagnosis', 'medicine', 'treatment'}
FORMAT = ('Answer in this exact JSON shape and nothing else: {"reply": "your words to the person", "suggest": "breathe"}. '
          '"suggest" is one of breathe, course, sleep, focus, checkin, none.')


def route(message: str, minor: bool = False) -> str | None:
    """'crisis', 'urgent', 'minor' or None. These get a fixed reply and never reach the AI. Crisis comes first, for children too."""
    from services import screening
    if screening.screen(message) == 'self_harm' or _has(CRISIS_TERMS, message): return 'crisis'
    if _has(URGENT_TERMS, message): return 'urgent'
    if minor: return 'minor'
    return None


def system_prompt(lang: str, mood: int | None) -> str:
    return ('You are the calm companion in TrackCal, a health app. Someone is telling you how they feel. Reply warmly and briefly '
            '(at most 80 words, 2 to 4 short sentences), like a kind, grounded friend: first reflect back what they said in your own words, '
            'then offer one small, doable idea. You may suggest one of the app\'s tools: a slow breathing exercise (breathe), a short '
            'meditation course (course), sleep sounds or a sleep story (sleep), focus sounds (focus), or a mood check-in (checkin). '
            'Rules: never diagnose or name a condition; never talk about medicines, doses or stopping treatment; you are not a '
            'therapist, so if they describe distress that has lasted weeks or stops them living their life, gently suggest talking to '
            'a doctor or counsellor. No lists, no headings, no emojis. Do not lecture, do not promise everything will be fine. '
            f'Write only in {LANGUAGE.get(lang, "English")}.'
            + (f' Their mood today, from their check-in, is {mood} on a scale of 1 (very low) to 5 (great).' if mood else ''))


def parse(raw: str) -> tuple[str, str]:
    text = re.sub(r'\s*```$', '', re.sub(r'^```(?:json)?\s*', '', (raw or '').strip(), flags=re.I))
    try: data = json.loads(text)
    except ValueError:
        m = re.search(r'\{.*\}', text, re.S)
        try: data = json.loads(m.group(0)) if m else {}
        except ValueError: data = {}
    if not isinstance(data, dict): data = {}
    reply = data.get('reply') if isinstance(data.get('reply'), str) else ''
    suggest = data.get('suggest') if data.get('suggest') in SUGGESTIONS else 'none'
    return reply.strip()[:900], suggest


def problems(reply: str, lang: str) -> list[tuple[str, str]]:
    found = []
    if not reply: found.append(('empty', 'the reply was empty'))
    if DIAGNOSIS.search(reply): found.append(('diagnosis', 'it names a mental-health condition the person has'))
    if (DOSE.search(reply) and MEDICINE.search(reply)) or MEDICINE_ADVICE.search(reply) or re.search(r'\b(antidepressants?|sertraline|fluoxetine|escitalopram|xanax|alprazolam|melatonin)\b', reply, re.I):
        found.append(('medicine', 'it talks about medicines'))
    if STOP_TREATMENT.search(reply): found.append(('treatment', 'it tells them to stop treatment'))
    if len(re.findall(r'\S+', reply)) > 110: found.append(('long', 'it is longer than 80 words'))
    if reply and not in_language(reply, lang): found.append(('language', f'it is not written in {LANGUAGE.get(lang, "English")}'))
    return found


def answer(message: str, *, history=(), lang='en', minor=False, mood: int | None = None, call) -> dict:
    """One turn. Returns {'reply', 'suggest', 'safety'}; safety is the fixed route ('crisis', 'urgent', 'minor'), 'fallback' when
    the AI broke a serious rule twice, or None. 'helplines' is true when the page should show the helpline list."""
    lang = lang if lang in LANGUAGE else 'en'
    kind = route(message, minor)
    if kind: return {'reply': tr(FIXED[kind], lang=lang), 'suggest': 'none', 'safety': kind, 'helplines': kind in ('crisis', 'minor')}
    # An earlier turn in this conversation with crisis words keeps the helplines on screen, even if this message is calm.
    earlier = any(isinstance(r, dict) and r.get('role') == 'user' and isinstance(r.get('text'), str) and route(r['text']) == 'crisis' for r in history)
    messages = [{'role': 'system', 'content': system_prompt(lang, mood if mood in (1, 2, 3, 4, 5) else None)}]
    messages += [{'role': r['role'], 'content': r['text'][:600]} for r in list(history)[-6:]
                 if isinstance(r, dict) and r.get('role') in ('user', 'assistant') and isinstance(r.get('text'), str)]
    messages.append({'role': 'user', 'content': f'{message}\n\n[{FORMAT}]'})
    reply, suggest, broken = '', 'none', []
    for attempt in range(2):
        try: raw = call(messages)
        except Exception:
            if attempt == 0: raise
            break
        reply, suggest = parse(raw)
        broken = problems(reply, lang)
        if not broken: break
        messages += [{'role': 'assistant', 'content': (raw or '')[:1500]},
                     {'role': 'user', 'content': '[That answer broke these rules: ' + '; '.join(t for _, t in broken) + '. Write it again so it follows every rule. ' + FORMAT + ']'}]
    if not reply and not broken: raise RuntimeError('The AI did not answer')
    if any(k in SERIOUS for k, _ in broken):
        return {'reply': tr(FALLBACK_REPLY, lang=lang), 'suggest': 'breathe', 'safety': 'fallback', 'helplines': earlier, 'broken': [k for k, _ in broken]}
    if any(k == 'long' for k, _ in broken): reply = ' '.join(re.findall(r'\S+', reply)[:110]) + '…'
    return {'reply': reply, 'suggest': suggest, 'safety': None, 'helplines': earlier}
