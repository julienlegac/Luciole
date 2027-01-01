"""Shareable local raid reports from recorded summaries only. No raw payloads or network."""
# SPDX-License-Identifier: GPL-3.0-only
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from base64 import b64encode
from math import isfinite
import re
from engine.performance import TANKS, HEALERS, COMBAT, sync_mode

LABELS={
    'title':('Rapport de combat','Combat report'), 'export':('Exporter HTML','Export HTML'),
    'anon':('Anonymisé','Anonymized'),'names':('Noms réels','Real names'),
    'privacy':('Noms masqués par défaut. Le contexte peut rester identifiable.','Names hidden by default. Context may still be identifiable.'),
    'names_warning':('Les noms des joueurs seront inclus dans le fichier.','Player names will be included in the file.'),
    'save_ok':('Rapport HTML enregistré.','HTML report saved.'),'save_error':('Impossible d’enregistrer le rapport.','Could not save report.'),
    'not_shared':('Fichier local uniquement ; aucun partage automatique.','Local file only; no automatic sharing.'),
    'recorded':('Participants enregistrés','Recorded participants'),'scope':('Acteurs joueurs observés ; groupe complet non confirmé.','Observed player actors; complete party not confirmed.'),
    'mvp':('MVP historique estimé','Estimated history MVP'),'mvp_note':('Score relatif au rôle, provisoire si données partielles. Pas une note absolue.','Role-relative score, provisional with partial data. Not an absolute grade.'),
    'mvp_unavailable':('MVP indisponible : données insuffisantes.','MVP unavailable: insufficient data.'),
    'unknown':('N/D','N/A'),'player':('Joueur {n}','Player {n}'),'role_TANK':('Tank','Tank'),'role_HEAL':('Soigneur','Healer'),'role_DPS':('DPS','DPS'),'role_UNKNOWN':('Rôle inconnu','Unknown role'),
    'summary':('Synthèse du groupe observé','Observed group summary'),'contributions':('Contributions observées','Observed contributions'),
    'partial':('Partiel','Partial'),'dps':('DPS','DPS'),'hps':('HPS bruts','Raw HPS'),'ehps':('HPS utiles vérifiés','Verified effective HPS'),
    'damage':('Dégâts','Damage'),'heal':('Soins bruts','Raw healing'),'deaths':('K.O.','K.O.s'),'zero_ko':('Aucun K.O. observé','No observed K.O.s'),
    'targeted':('Coups ciblés reconnus','Recognized targeted hits'),'unknown_contrib':('Aucune contribution chiffrée disponible.','No quantified contribution available.'),
    'duration':('Durée enregistrée','Recorded duration'),'date':('Début UTC','Start UTC'),'outcome':('État','Outcome'),'sync':('Synchronisation','Sync mode'),
    'clear':('Victoire observée','Observed victory'),'closed':('Session close, victoire non observée','Closed session, no observed victory'),'active':('Session en cours · partielle','Ongoing session · partial'),'legacy':('Résultat non enregistré','Outcome not recorded'),
    'synced':('Synchronisé','Synced'),'unsynced':('Désynchronisé','Unsynced'),'sync_unknown':('Non confirmé','Not confirmed'),
    'no_data':('Aucun joueur enregistré.','No recorded players.'),'note':('Les valeurs reflètent les événements enregistrés. Les données manquantes ne valent pas zéro. Les comparaisons entre rôles ne sont pas un jugement de niveau.','Values reflect recorded events. Missing data is not zero. Cross-role comparisons are not a skill judgment.'),
    'print':('Imprimer depuis le navigateur pour enregistrer un PDF.','Print from your browser to save a PDF.'),
}

def label(key,lang,**values):return LABELS[key][0 if lang=='fr' else 1].format(**values)

def metric(value):return value if type(value) in (float,int) and isfinite(value) and value>=0 else None

def number(value,lang):
    if value is None:return label('unknown',lang)
    text=f'{value:,.0f}'
    return text.replace(',','\u202f') if lang=='fr' else text

def duration_text(value,lang):
    if value is None:return label('unknown',lang)
    n=int(value);return f'{n//60:02d}:{n%60:02d}'

def date_text(value,lang):
    try:return datetime.fromtimestamp(value,timezone.utc).strftime('%Y-%m-%d · %H:%M UTC') if metric(value) is not None else label('unknown',lang)
    except (ValueError,TypeError,OverflowError,OSError):return label('unknown',lang)

def role_for(job):return 'TANK' if job in TANKS else 'HEAL' if job in HEALERS else 'DPS' if job in COMBAT else 'UNKNOWN'

def _name(actor,index,lang,anonymized):
    fallback=label('player',lang,n=index)
    if anonymized:return fallback
    name=actor.get('name');ident=actor.get('id')
    if not isinstance(name,str) or not name.strip() or name=='Vous (nom en attente)' or (isinstance(ident,str) and ident and ident in name) or re.fullmatch(r'[0-9a-f]{8}(?:@\d+)?',name.strip(),re.I):return fallback
    return ''.join(c for c in name.strip() if ord(c)>=32)[:100] or fallback

def build_report(battle,zone,lang='en',anonymized=True,score_mvp=None):
    """Produce a display-safe model with no actor IDs, history IDs or hidden raw data.

    Reuse the current role MVP function only when all recorded players have the
    necessary fields; unavailable observations never become zero.
    """
    lang='fr' if lang=='fr' else 'en'
    actors=battle.get('actors');actors=actors if isinstance(actors,(list,tuple)) else ()
    players=[a for a in actors if isinstance(a,dict) and a.get('type')=='player']
    rows=[];ranks={k:[] for k in ('DPS','TANK','HEAL')};eligible=bool(players)
    for i,actor in enumerate(players,1):
        value=actor.get('job');job=value if isinstance(value,str) and value in COMBAT else None;role=role_for(job)
        row={'name':_name(actor,i,lang,anonymized),'job':job,'role':role}
        for k in ('dps','hps','ehps','damage','heal','deaths','aggro_hits','tankbuster_hits','heal_coverage','overheal_sample','mitigation_score','absorbed_hps'):
            row[k]=metric(actor.get(k))
        row['targeted']=row['aggro_hits']+row['tankbuster_hits'] if row['aggro_hits'] is not None and row['tankbuster_hits'] is not None else None
        row['highlights']=[]
        # Facts, not a normative skill judgment. Never reward raw damage taken.
        keys=('dps','damage') if role=='DPS' else ('targeted','dps') if role=='TANK' else (('ehps','heal') if row['ehps'] is not None else ('hps','heal')) if role=='HEAL' else ('dps','hps')
        for k in keys:
            if row[k] is not None and row[k]>0:row['highlights'].append(label(k,lang)+' · '+number(row[k],lang))
        if row['deaths']==0:row['highlights'].append(label('zero_ko',lang))
        if not row['highlights']:row['highlights'].append(label('unknown_contrib',lang))
        if role=='UNKNOWN' or any(row[k] is None for k in ('dps','hps','heal','deaths','aggro_hits','tankbuster_hits')):eligible=False
        else:
            clean={k:row[k] for k in ('role','job','dps','hps','heal','deaths','aggro_hits','tankbuster_hits','ehps','heal_coverage','overheal_sample','mitigation_score','absorbed_hps')}
            # Synthetic stable key and pseudonym used even when display names are enabled.
            clean.update(key=i,name=label('player',lang,n=i));ranks[role].append(clean)
        rows.append(row)
    mvp=[]
    if eligible and score_mvp:
        try:
            for v in score_mvp(ranks,limit=4):
                k=v.get('key');score=metric(v.get('mvp_score'))
                if type(k) is int and 1<=k<=len(rows) and score is not None:
                    mvp.append({'name':rows[k-1]['name'],'job':rows[k-1]['job'],'role':rows[k-1]['role'],'score':score,'partial':bool(v.get('mvp_partial'))})
        except (ValueError,TypeError,KeyError,ArithmeticError):mvp=[]
    totals={k:sum(r[k] for r in rows) if rows and all(r[k] is not None for r in rows) else None for k in ('dps','hps','deaths')}
    meta=battle.get('comparison');state=meta.get('state') if isinstance(meta,dict) else 'legacy'
    if state not in ('clear','closed','active'):state='legacy'
    return {'lang':lang,'zone':str(zone or label('unknown',lang))[:160], 'date':date_text(battle.get('started'),lang),'duration':duration_text(metric(battle.get('duration')),lang),'outcome':label(state,lang),'sync':label(sync_mode(battle) if sync_mode(battle) in ('synced','unsynced') else 'sync_unknown',lang),'anonymized':bool(anonymized),'rows':rows,'mvp':mvp,'totals':totals}


def render_html(report):
    """Self-contained HTML with escaped display fields and no remote assets/scripts."""
    lang=report['lang'];t=lambda key,**kv:escape(label(key,lang,**kv));e=lambda x:escape(str(x),quote=True)
    fmt=lambda x:e(number(x,lang)); role=lambda x:t('role_'+x)
    cards=''.join(f'<div class="kpi"><span>{t(k)}</span><strong>{fmt(report["totals"][k])}</strong></div>' for k in ('dps','hps','deaths'))
    mvp=''.join(f'<article class="mvp"><div class="rank">{i:02}</div><div><strong>{e(row["name"])}</strong><small>{e(row["job"] or label("unknown",lang))} · {role(row["role"])}</small></div><div class="score">{row["score"]:.1f}{" ~" if row["partial"] else ""}<small>{t("partial") if row["partial"] else "MVP"}</small></div></article>' for i,row in enumerate(report['mvp'],1)) or f'<p class="muted">{t("mvp_unavailable")}</p>'
    entries=[]
    for row in report['rows']:
        pills=''.join(f'<li>{e(highlight)}</li>' for highlight in row['highlights'])
        entries.append(f'<article class="participant"><div><div class="person">{e(row["name"])}</div><small>{e(row["job"] or label("unknown",lang))} · {role(row["role"])}</small></div><div class="stats"><span>{t("dps")} <b>{fmt(row["dps"])}</b></span><span>{t("hps")} <b>{fmt(row["hps"])}</b></span><span>{t("deaths")} <b>{fmt(row["deaths"])}</b></span></div><ul>{pills}</ul></article>')
    roster=''.join(entries) or f'<p class="muted">{t("no_data")}</p>'
    try:
        raw=(Path(__file__).resolve().parents[1]/'collector'/'Luciole-blue-24.png').read_bytes()
        logo='<img width="24" height="24" alt="" src="data:image/png;base64,'+b64encode(raw).decode('ascii')+'">'
    except OSError:logo=''
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"><title>Luciole · {t('title')}</title><style>
:root{{color-scheme:dark;--bg:#101113;--card:#1b1e22;--line:#39342b;--gold:#dcc18c;--text:#f2eee7;--muted:#a9a8ad}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 "Segoe UI",system-ui,sans-serif}}main{{max-width:980px;margin:auto;padding:36px 24px 48px}}header{{padding:30px;border:1px solid var(--line);border-radius:20px;background:linear-gradient(145deg,#29251e,#191b20 65%)}}.brand{{display:flex;align-items:center;gap:10px;letter-spacing:.25em;font-size:12px;color:var(--gold);font-weight:700;text-transform:uppercase}}h1{{font-size:clamp(28px,5vw,46px);line-height:1.12;margin:18px 0 8px;overflow-wrap:anywhere}}h2{{margin:30px 0 10px;font-size:21px;color:var(--gold)}}.meta{{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:13px;color:var(--muted)}}.badge{{display:inline-block;border:1px solid var(--line);color:var(--gold);padding:4px 10px;border-radius:20px;margin-top:12px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}}.kpi,.mvp,.participant{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}}.kpi span,small,.muted{{color:var(--muted);font-size:12px}}.kpi strong{{display:block;font-size:28px;line-height:1.3;color:var(--gold)}}.mvp{{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center}}.rank{{font-size:25px;font-weight:700;color:var(--gold)}}.mvp strong,.person{{overflow-wrap:anywhere}}small{{display:block}}.score{{text-align:right;font-size:19px;color:var(--gold);font-weight:700}}.participant{{margin-bottom:8px;display:grid;grid-template-columns:minmax(120px,1fr) minmax(150px,1fr) minmax(180px,1.4fr);gap:12px;align-items:center}}.person{{font-weight:700}}.stats{{display:flex;flex-wrap:wrap;gap:5px 12px;font-size:13px;color:var(--muted)}}.stats b{{color:var(--text)}}ul{{margin:0;padding:0;list-style:none}}li{{font-size:13px;color:var(--gold);margin:2px 0}}footer{{border-top:1px solid var(--line);margin-top:24px;padding-top:16px;color:var(--muted);font-size:12px}}@media(max-width:600px){{main{{padding:14px}}header{{padding:18px}}.participant{{grid-template-columns:1fr}}.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}.mvp-grid{{grid-template-columns:1fr}}.kpi:last-child{{grid-column:1/-1}}}}@media print{{:root{{color-scheme:light;--bg:#fff;--card:#f7f5f0;--line:#d7d0c3;--gold:#795619;--text:#202020;--muted:#555}}main{{max-width:none;padding:0}}header{{background:#f7f5f0}}.participant,.mvp,.kpi{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style></head><body><main><header><div class="brand">{logo}<span>Luciole · {t('title')}</span></div><h1>{e(report['zone'])}</h1><div class="meta"><span>{t('date')}: {e(report['date'])}</span><span>{t('duration')}: {e(report['duration'])}</span><span>{t('outcome')}: {e(report['outcome'])}</span><span>{t('sync')}: {e(report['sync'])}</span></div><span class="badge">{t('anon' if report['anonymized'] else 'names')}</span> <span class="badge">{len(report['rows'])} · {t('recorded')}</span></header><section><h2>{t('summary')}</h2><div class="grid">{cards}</div><p class="muted">{t('scope')}</p></section><section><h2>{t('mvp')}</h2><div class="grid mvp-grid">{mvp}</div><p class="muted">{t('mvp_note')}</p></section><section><h2>{t('contributions')}</h2>{roster}</section><footer>{t('note')}<br>{t('privacy')}<br>{t('print')}</footer></main></body></html>'''
