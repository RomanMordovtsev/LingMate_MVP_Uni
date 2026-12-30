"""Roadmap 4.5 slice 2: doctor's visit + weekend trip projects, in-progress projects first."""
from datetime import datetime

from core import projects as pj
from core.persona import tone_issues

ES = pj.projects_for("es")


def test_new_projects_load_with_three_steps():
    for pid in ("cita-medico", "plan-finde"):
        pr = ES[pid]
        assert [s.id for s in pr.steps][0] == "modelo" and pr.steps[-1].id == "final" and len(pr.steps) == 3
        assert pr.steps[0].model


def test_every_part_has_unique_id_per_step_and_final_covers_earlier_parts():
    for pr in ES.values():
        for st in pr.steps:
            ids = [p.id for p in st.parts]
            assert len(ids) == len(set(ids)), (pr.id, st.id)
    for pid in ("cita-medico", "plan-finde"):            # the final text gathers the parts of steps 1–2
        steps = ES[pid].steps
        earlier = {p.id for st in steps[:-1] for p in st.parts}
        assert earlier <= {p.id for p in steps[-1].parts}


def test_doctor_project_checks():
    pr = ES["cita-medico"]
    s2 = pr.steps[1]
    r = pj.check_step(s2, "Me duelen los oídos desde ayer. No he tomado nada.")
    assert r["ok"]
    r = pj.check_step(s2, "Tengo tos.")
    assert set(r["missing_ru"]) == {"с каких пор", "что уже принимал(а)"}
    final = ("Buenas tardes. Quería una cita con la doctora. Estoy resfriada y tengo fiebre desde hace tres días. "
             "Estoy tomando ibuprofeno. ¿Cada cuánto lo tomo? Gracias.")
    assert pj.check_step(pr.steps[2], final)["ok"]


def test_doctor_project_goals():
    pr = ES["cita-medico"]
    assert pr.fits("relocated") and pr.fits("travel")
    assert not pr.fits("planning_move") and pr.fits("planning_move", started=True)


def test_trip_project_full_run():
    pr, st = ES["plan-finde"], {}
    assert pj.submit(pr, st, "modelo", "¡Hola, gente! ¿Os apetece ir a Bilbao el domingo?", datetime(2027, 1, 2, 10))["ok"]
    r = pj.submit(pr, st, "plan", "Vamos en tren. Quedamos a las diez en la estación. Primero vemos el museo.",
                  datetime(2027, 1, 3, 10))
    assert r["ok"]
    final = ("¡Hola, chicas! ¿Qué os parece si el sábado vamos a Laguardia? Podemos ir en coche. "
             "Nos vemos a las diez en la plaza. Luego comemos allí. ¿Quién se apunta?")
    out = pj.submit(pr, st, "final", final, datetime(2027, 1, 4, 10))
    assert out["ok"] and out["status"]["product"] == final
    miss = pj.check_step(pr.steps[2], "Hola. Vamos a Laguardia el sábado.")["missing_ru"]
    assert "вопрос, кто едет" in miss and "на чём едем" in miss


def test_ordered_in_progress_first_done_last():
    d = datetime(2027, 1, 2, 10)
    states = {"carta-casero": {}, "cita-medico": {}, "plan-finde": {}}
    pj.submit(ES["plan-finde"], states["plan-finde"], "modelo", "Hola, chicos: ¿vamos a Bilbao el sábado?", d)
    st = states["carta-casero"]
    for i, (sid, text) in enumerate([
            ("modelo", "Hola Javier: le escribo porque la calefacción no funciona."),
            ("peticion", "¿Podría venir mañana por la tarde?"),
            ("final", "Hola Javier: la calefacción no funciona desde el lunes. ¿Podría venir alguien esta "
                      "semana? Estoy en casa por las tardes. Muchas gracias. Un saludo, Roman")]):
        assert pj.submit(ES["carta-casero"], st, sid, text, d.replace(day=2 + i))["ok"]
    today = d.replace(day=10).date()
    out = pj.ordered([pj.status(ES[k], v, today) for k, v in states.items()])
    assert [s["id"] for s in out] == ["plan-finde", "cita-medico", "carta-casero"]


def test_texts_keep_yuji_tone():
    for pid in ("cita-medico", "plan-finde"):
        pr = ES[pid]
        texts = [pr.title_ru, pr.product_ru] + [t for s in pr.steps for t in (s.title_ru, s.task_ru)]
        for t in texts:
            assert not tone_issues(t), t
