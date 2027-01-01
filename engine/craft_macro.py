"""Native FFXIV macro text from a successful offline craft simulation."""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from engine.craft_coach import _ACTIONS, _catalog

CLIENT_LANGUAGES=("fr","en","de","ja")
MAX_LINES=20

@dataclass(frozen=True)
class CraftMacro:
    blocks: tuple[str, ...]
    cp_used: int
    cp_available: int


def macro_language(language):
    return language if language in CLIENT_LANGUAGES else "en"


def build_macro(plan, language):
    """Use only the pinned game action names, not UI translations or guessed labels.

    Conservative 3-second waits keep each instruction on one line and apply
    even at the boundary of each manually started block.
    """
    if language not in CLIENT_LANGUAGES or not plan or not plan.complete or not plan.steps:
        return None
    cp=plan.initial_cp
    if type(cp) is not int or cp<0:
        return None
    names=_catalog().get("names",{}).get(language,{})
    lines=[]
    previous=cp
    for step in plan.steps:
        if step.action not in _ACTIONS or type(step.cp) is not int or not 0<=step.cp<=previous:
            return None
        name=names.get(step.action)
        if not isinstance(name,str) or not name.strip() or any(c in name for c in ('"','\r','\n')):
            return None
        lines.append(f'/ac "{name}" <wait.3>')
        previous=step.cp
    blocks=tuple("\n".join(lines[i:i+MAX_LINES]) for i in range(0,len(lines),MAX_LINES))
    return CraftMacro(blocks,cp-previous,cp)
