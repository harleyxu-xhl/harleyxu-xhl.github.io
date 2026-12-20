"""Shared example traces and SVG chart builders for FrameLab's website."""
import html
import json

# Example 10-minute comparison traces (not device accuracy claims), matching FrameLab's store visuals.
FLOOR_FPS = 60
FRAMES_MED = [64, 65, 63, 64, 62, 63, 62, 63, 61, 62, 62, 61, 63, 62, 61, 62, 60, 62]
FRAMES_HIGH = [63, 62, 61, 60, 59, 58, 57, 56, 55, 55, 54, 55, 54, 53, 55, 54, 54, 53]

# Hero interactive scenarios: real readings philosophy (Precise, Quick estimate ≈, Missing —).
SCENARIOS = [
    {
        'id': 'med',
        'mode': 'precise',
        'fps': '62',
        'prefix': '',
        'unit': 'FPS',
        'temp': '37.7°C',
        'power': '−4.2 W',
        'badge_key': 'badge_precise',
        'note_key': 'note_med',
        'state': 'ok',
        'series': [63, 64, 62, 63, 61, 62, 63, 62, 61, 62, 62, 61, 63, 62, 61, 62, 62, 62],
    },
    {
        'id': 'high',
        'mode': 'precise',
        'fps': '55',
        'prefix': '',
        'unit': 'FPS',
        'temp': '41.4°C',
        'power': '−5.8 W',
        'badge_key': 'badge_precise',
        'note_key': 'note_high',
        'state': 'warm',
        'series': [62, 61, 60, 59, 58, 57, 56, 56, 55, 54, 55, 54, 55, 53, 54, 55, 54, 55],
    },
    {
        'id': 'quick',
        'mode': 'quick',
        'fps': '58',
        'prefix': '≈',
        'unit': 'FPS',
        'temp': '38.2°C',
        'power': '−4.4 W',
        'badge_key': 'badge_quick',
        'note_key': 'note_quick',
        'state': 'quick',
        'series': None,
    },
    {
        'id': 'missing',
        'mode': 'precise',
        'fps': '—',
        'prefix': '',
        'unit': 'FPS',
        'temp': '37.9°C',
        'power': '−2.1 W',
        'badge_key': 'badge_missing',
        'note_key': 'note_missing',
        'state': 'missing',
        'series': [62, 61, 62, 60, 61, 62, None, None, None, None, None, None, None, None, None, None, None, None],
    },
]

STYLES = ('pill', 'vertical', 'frameless')


def _polyline(points, x_of, y_of):
    segs = []
    cur = []
    for i, val in enumerate(points):
        if val is None:
            if len(cur) >= 2:
                segs.append('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in cur))
            cur = []
        else:
            cur.append((x_of(i), y_of(val)))
    if len(cur) >= 2:
        segs.append('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in cur))
    return ' '.join(segs)


def sparkline_svg(series, width=64, height=20, floor=60):
    if not series:
        return ''
    valid = [v for v in series if v is not None]
    lo, hi = min(valid + [floor]) - 3, max(valid + [floor]) + 3
    step = width / max(1, len(series) - 1)
    y_of = lambda v: height - 2 - (v - lo) / max(1, hi - lo) * (height - 4)
    path_d = _polyline(series, lambda i: i * step, y_of)
    fy = y_of(floor)
    return (
        f'<svg class="spark" viewBox="0 0 {width} {height}" aria-hidden="true">'
        f'<line x1="0" y1="{fy:.1f}" x2="{width}" y2="{fy:.1f}" stroke="currentColor" '
        f'stroke-opacity="0.32" stroke-width="1" stroke-dasharray="2.5 2.5"/>'
        f'<path d="{path_d}" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def scenarios_data(text):
    out = []
    for s in SCENARIOS:
        label = text['scenarios'][s['id']]
        note = text['notes'][s['note_key']]
        badge = text['badges'][s['badge_key']]
        said = text['announce'].format(
            label=label,
            fps=(s['prefix'] + s['fps']) if s['fps'] != '—' else text['no_reading'],
            temp=s['temp'],
            power=s['power'],
            note=note,
        )
        out.append({
            **s,
            'label': label,
            'badge': badge,
            'note': note,
            'said': said,
            'spark': sparkline_svg(s['series']),
        })
    return out


def scenario_buttons(text):
    rows = []
    for i, s in enumerate(SCENARIOS):
        checked = ' checked' if i == 0 else ''
        val = (s['prefix'] + s['fps']) if s['fps'] != '—' else '—'
        rows.append(
            f'            <label class="mode-row" data-state="{s["state"]}">\n'
            f'              <input type="radio" name="scenario" value="{i}"{checked}>\n'
            f'              <span class="mode-name">{html.escape(text["scenarios"][s["id"]])}</span>\n'
            f'              <span class="mode-meta">{html.escape(text["scenario_meta"][s["id"]])}</span>\n'
            f'              <span class="mode-val">{html.escape(val)} <em>{s["unit"]}</em></span>\n'
            f'            </label>'
        )
    return '\n'.join(rows)


def compare_chart_svg(text):
    w, h = 640, 220
    pad_l, pad_r, pad_t, pad_b = 14, 14, 18, 28
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    lo, hi = 48, 68
    step = plot_w / (len(FRAMES_MED) - 1)
    x_of = lambda i: pad_l + i * step
    y_of = lambda v: pad_t + plot_h - (v - lo) / (hi - lo) * plot_h
    d_med = _polyline(FRAMES_MED, x_of, y_of)
    d_high = _polyline(FRAMES_HIGH, x_of, y_of)
    fy = y_of(FLOOR_FPS)
    t_mid = html.escape(text['chart_mid'])
    t_start = html.escape(text['chart_start'])
    t_end = html.escape(text['chart_end'])
    return (
        f'<svg class="cmp-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(text["cmp_chart_alt"], quote=True)}">'
        f'<line class="cmp-grid" x1="{pad_l}" y1="{y_of(65):.1f}" x2="{w - pad_r}" y2="{y_of(65):.1f}"/>'
        f'<line class="cmp-floor" x1="{pad_l}" y1="{fy:.1f}" x2="{w - pad_r}" y2="{fy:.1f}"/>'
        f'<line class="cmp-grid" x1="{pad_l}" y1="{y_of(55):.1f}" x2="{w - pad_r}" y2="{y_of(55):.1f}"/>'
        f'<line class="cmp-grid" x1="{pad_l}" y1="{y_of(50):.1f}" x2="{w - pad_r}" y2="{y_of(50):.1f}"/>'
        f'<text class="cmp-axis" x="{pad_l}" y="{fy - 6:.1f}">60 FPS</text>'
        f'<path class="cmp-line high" d="{d_high}"/>'
        f'<path class="cmp-line med" d="{d_med}" pathLength="1"/>'
        f'<text class="cmp-axis" x="{pad_l}" y="{h - 6}">{t_start}</text>'
        f'<text class="cmp-axis" x="{w / 2:.1f}" y="{h - 6}" text-anchor="middle">{t_mid}</text>'
        f'<text class="cmp-axis" x="{w - pad_r}" y="{h - 6}" text-anchor="end">{t_end}</text>'
        f'</svg>'
    )
