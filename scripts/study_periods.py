"""Cross-check archived sets on real reset dates, withholding the last 34 days."""

import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs" / "agenda"


def read(name):
    with (root / f"{name}.csv").open(encoding="utf-8") as source:
        return list(csv.DictReader(source))


def contains(intervals, day):
    return any(s[:10] <= day <= s[-10:] for s in intervals.split())


def compare(series, lag, dates):
    return [
        day
        for day in dates
        if day - timedelta(days=lag) in series
        and series[day] != series[day - timedelta(days=lag)]
    ]


def run():
    days = [date.fromisoformat(x["dia"]) for x in read("jornadas")]
    train = [d for d in days if d < date(2026, 11, 17)]
    test = [d for d in days if d not in train]
    assert len(train) == 53 and len(test) == 34
    rows = read("actividades")
    series = defaultdict(lambda: {d: set() for d in days})
    for row in read("interactuables_dia"):
        day = date.fromisoformat(row["dia"])
        series["Partición"][day].add(row["particion"])
        series["Interactuable de Trono"][day].add(row["trono"])
    for r in rows:
        key = r["tipo"] + " " + r["categoria"]
        for d in days:
            for field in ("fechas", "foco_fechas", "desafios_fechas"):
                if not contains(r[field], str(d)):
                    continue
                series[key + " " + field][d].add(r["hash"])
                if field == "fechas":
                    if r["tipo"] == "1686739444" and r["nombre"].endswith(
                        (": Avanzado", ": Experto", ": Maestro")
                    ):
                        campaign = (
                            "Eclipse"
                            if r["destino"] in {"Neomuna", "Órbita de Neptuno"}
                            else "La Reina Bruja"
                        )
                        series[campaign][d].add(r["hash"])
                    if r["hash"] in {"845208861", "2294600711", "3172067552"}:
                        series["Historia de la Luna"][d].add(r["hash"])
                    for prefix in (
                        "Simulación:",
                        "Altar de Reflexión:",
                        "Sobrecarga del terminal:",
                        "El Manantial:",
                        "Ocaso:",
                    ):
                        if r["nombre"].startswith(prefix):
                            series[prefix][d].add(r["hash"])
                    if r["tipo"] == "2292427391":
                        area, mode, *_ = r["nombre"].split(": ")
                        series["Territorio zona"][d].add(area)
                        series["Territorio modalidad"][d].add(mode)
    print(
        "serie,periodo_dias,pares_entrenamiento,aciertos_reserva,dias_reserva,errores"
    )
    for label, values in sorted(series.items()):
        if len({frozenset(values[d]) for d in train}) < 2:
            continue
        for period in range(1, 36):
            if compare(values, period, train):
                continue
            # Freeze by calendar phase at the training cutoff. Never learn from the holdout.
            template = {d.toordinal() % period: values[d] for d in train}
            targets = [d for d in test if d.toordinal() % period in template]
            errors = [
                d for d in targets if template[d.toordinal() % period] != values[d]
            ]
            pairs = sum(d - timedelta(days=period) in values for d in train)
            print(
                label,
                period,
                pairs,
                len(targets) - len(errors),
                len(targets),
                " ".join(map(str, errors)),
                sep=",",
            )
            break
        else:
            print(label, "sin ajuste", "", "", "", "", sep=",")
    # Separate long-cycle hypotheses. One observed weekly slot can cover several dates.
    for label, weeks in (
        ("Eclipse", 5),
        ("La Reina Bruja", 6),
        ("556925641 Misión desafios_fechas", 6),
        ("332181804 Caza de Pesadillas fechas", 8),
        ("2043403989 Incursión desafios_fechas", 9),
        ("608898761 Mazmorra desafios_fechas", 10),
    ):
        slots = {}
        errors = []
        total = 0
        for day, hashes in series[label].items():
            week = (day - date(2026, 9, 22)).days // 7
            if week < weeks:
                assert slots.setdefault(week, hashes) == hashes and hashes
            else:
                total += 1
                if slots[week % weeks] != hashes:
                    errors.append(day)
        print(
            label + " semanal",
            weeks * 7,
            "",
            total - len(errors),
            total,
            " ".join(map(str, errors)),
            sep=",",
        )


if __name__ == "__main__":
    run()
