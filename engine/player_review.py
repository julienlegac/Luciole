"""Conservative per-player observations from saved combat summaries only."""
# SPDX-License-Identifier: GPL-3.0-only
from engine.raid_report import metric, role_for, number

# Descriptive flag, not a performance target: review if >= half of fully
# verified direct healing was excess. Context and shielding may explain it.
OVERHEAL_REVIEW_PCT = 50

def review_player(actor, battle, lang="en"):
    fr = lang == "fr"
    def t(a,b): return a if fr else b
    def fmt(x): return number(x,lang)
    def val(k): return metric(actor.get(k))
    good, review, limits = [], [], []
    if actor.get("type") != "player":
        return good, review, [t("Bilan réservé aux personnages joueurs.","Review is available for player characters only.")]
    role=role_for(actor.get("job"))
    deaths=val("deaths")
    if deaths == 0: good.append(t("Aucun K.O. observé.","No observed K.O.s."))
    elif deaths is not None:
        review.append(t(f"{fmt(deaths)} K.O. observé(s) : revoir les passages concernés ; la cause reste inconnue.",f"{fmt(deaths)} observed K.O.(s): review those moments; the cause is unknown."))
    else: limits.append(t("K.O. non enregistrés.","K.O.s not recorded."))
    dps=val("dps"); damage=val("damage")
    if dps is not None and dps>0:
        good.append(t(f"Contribution offensive observée : {fmt(dps)} DPS.",f"Observed offensive contribution: {fmt(dps)} DPS."))
    elif damage is not None and damage>0:
        good.append(t(f"Dégâts observés : {fmt(damage)}.",f"Observed damage: {fmt(damage)}."))
    if role=="DPS" and dps==0 and damage==0:
        review.append(t("Aucun dégât enregistré : vérifier la capture et le contexte avant d'évaluer la rotation.","No recorded damage: check capture and context before assessing rotation."))
    if role=="HEAL":
        exact=val("ehps"); over=val("overheal"); coverage=val("heal_coverage"); raw=val("hps")
        if exact is not None and exact>0: good.append(t(f"Soins directs utiles vérifiés : {fmt(exact)} HPS.",f"Verified effective direct healing: {fmt(exact)} HPS."))
        elif raw is not None and raw>0: good.append(t(f"Soins bruts observés : {fmt(raw)} HPS (utilité non confirmée).",f"Observed raw healing: {fmt(raw)} HPS (effectiveness unconfirmed)."))
        if over is not None and over<=100 and exact is not None and raw is not None and raw>0 and (coverage is None or coverage==100):
            if over>=OVERHEAL_REVIEW_PCT: review.append(t(f"Overheal vérifié : {fmt(over)} % (seuil descriptif ≥ 50 %). Revoir les soins excédentaires selon la phase.",f"Verified overheal: {fmt(over)}% (descriptive threshold ≥ 50%). Review excess healing in context."))
            else: good.append(t(f"Soins excédentaires vérifiés : {fmt(over)} % (moins de la moitié).",f"Verified overheal: {fmt(over)}% (less than half)."))
        else:
            sample=val("overheal_sample")
            if sample is not None and 0<=sample<=100 and coverage is not None and 0<coverage<100:
                low=sample*coverage/100;high=low+100-coverage
                limits.append(t(f"Overheal : {fmt(sample)} % sur {fmt(coverage)} % du montant direct vérifié. Total possible : {low:.1f}–{high:.1f} % ; pas d'estimation unique.",f"Overheal: {fmt(sample)}% of the {fmt(coverage)}% verified direct-heal amount. Possible total: {low:.1f}–{high:.1f}%; no single estimate."))
            else: limits.append(t("Overheal incomplet ou indisponible : aucune extrapolation.","Overheal partial or unavailable: no extrapolation."))
        limits.append(t("Les soins périodiques et l’absorption des boucliers ne sont pas attribués aux soins directs ; besoins du groupe non établis.","Periodic healing and shield absorption are not attributed to direct healing; group needs are unconfirmed."))
    if role=="TANK":
        observed,checked=val("guard_observed"),val("guard_checked")
        if checked is not None and checked>0 and observed is not None and 0<observed<=checked:
            good.append(t(f"Protection observée : {fmt(observed)}/{fmt(checked)} effets vérifiés.",f"Guard observed: {fmt(observed)}/{fmt(checked)} checked effects."))
        limits.append(t("Mitigation totale et attribution des attaques non établies : dégâts reçus ≠ qualité du tank.","Total mitigation and attack responsibility are unconfirmed: damage taken is not tank quality."))
    if role=="TANK" and checked is not None and checked>0 and observed is not None and 0<=observed<checked:
        review.append(t(f"Protection personnelle non observée sur {fmt(checked-observed)}/{fmt(checked)} coups vérifiés : revoir les attaques concernées, sans supposer qu'une protection était nécessaire.",f"Personal guard not observed on {fmt(checked-observed)}/{fmt(checked)} checked hits: review those attacks without assuming guard was required."))
    if role=="UNKNOWN": limits.append(t("Job ou rôle non confirmé.","Job or role unconfirmed."))
    if not good: good.append(t("Aucun point positif chiffrable dans les données disponibles.","No quantified positive observation in the available data."))
    if not review: review.append(t("Aucun axe d'amélioration établi par ces mesures seules.","No improvement area established by these measurements alone."))
    meta=battle.get("comparison")
    if actor.get("id") is not None and actor.get("id")==battle.get("local_id") and isinstance(meta,dict) and not meta.get("mixed"):
        level=metric(meta.get("level"))
        if level is not None and level>0: limits.append(t(f"Niveau personnel observé : {fmt(level)} (synchro non déduite).",f"Observed personal level: {fmt(level)} (sync not inferred)."))
    limits.append(t("Historique : effets enregistrés sur la session ; le combat en direct filtre les fenêtres hostiles.","History: recorded session effects; live combat filters hostile windows."))
    limits.append(t("Pas de comparaison de niveau, d'équipement, de mécanique ou de temps mort sans données fiables.","No level, gear, mechanic or downtime comparison without reliable data."))
    return good, review, limits
