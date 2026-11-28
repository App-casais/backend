"""Regras puras do relatório de conexão (motor de regras, sem IA)."""

DISCLAIMER = "Uma pontuação alta não prova que o relacionamento é saudável; este resumo apenas descreve as respostas."


def is_countable(answer):
    """Resposta entra na pontuação do relatório: existe, foi enviada e não foi retirada/pulada."""
    return answer is not None and getattr(answer, "submitted_at", None) is not None \
        and getattr(answer, "withdrawn_at", None) is None


def build_report(rows):
    """rows: dicts já filtrados {question_id, prompt, theme, correct: bool, mark: str|None}."""
    total = len(rows)
    correct = sum(1 for r in rows if r["correct"])
    themes = {}
    for r in rows:
        t = themes.setdefault(r["theme"], {"theme": r["theme"], "correct": 0, "total": 0})
        t["total"] += 1
        t["correct"] += 1 if r["correct"] else 0
    by_theme = sorted(themes.values(), key=lambda t: t["theme"])
    pick = lambda mark: [{"question_id": r["question_id"], "prompt": r["prompt"]} for r in rows if r.get("mark") == mark]
    want = pick("WANT_TO_TALK")
    suggestions = []
    gaps = sorted((t for t in by_theme if t["correct"] < t["total"]), key=lambda t: (t["correct"] - t["total"], t["theme"]))
    for t in gaps[:2]:
        suggestions.append(f"No tema {t['theme']} houve diferenças entre o que cada um respondeu e imaginou. Que tal conversar sobre ele com calma?")
    if want:
        suggestions.append("Vocês marcaram perguntas que querem conversar. Escolham uma delas para a próxima conversa.")
    if not suggestions:
        suggestions.append("Escolham um tema de que gostaram e continuem conversando sobre ele no seu ritmo.")
    return {
        "totals": {"correct": correct, "total": total, "percent": round(100 * correct / total, 1) if total else 0},
        "by_theme": by_theme,
        "surprises": pick("SURPRISED"),
        "want_to_talk": want,
        "suggestions": suggestions,
        "note": DISCLAIMER,
    }
