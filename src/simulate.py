"""Stage 5 - business test: which hours should the depot charge in?

For every day in the test year, the vans are parked in a fixed window and need
a set number of charging hours. Each strategy picks its hours; the score is
the ACTUAL wind + solar share of the hours it picked (equal power per hour).
"""
import pandas as pd


def simulate(preds, data, cfg, start_hour, end_hour, hours_needed):
    local = preds["Start date"].dt.tz_convert(cfg["timezone"])
    h = local.dt.hour
    if start_hour < end_hour:                                   # daytime, e.g. 10-16
        in_window = (h >= start_hour) & (h < end_hour)
        day = local.dt.date
    else:                                                       # overnight, e.g. 18-06
        in_window = (h >= start_hour) | (h < end_hour)
        day = (local - pd.Timedelta(hours=end_hour)).dt.date    # 18:00-06:00 = one night

    groups = preds[in_window].groupby(day[in_window])
    length = (end_hour - start_hour) % 24
    complete = groups.size()[lambda s: s >= length - 1].index  # skip incomplete days

    # Fixed schedule: the window hours that were greenest on average in the
    # TRAINING year only, so no test data is used to choose them
    window_hours = [(start_hour + i) % 24 for i in range(length)]
    train_avg = data[data["period"] < preds["period"].min()].groupby("hour")["share_actual"].mean()
    best_hours = train_avg.loc[window_hours].nlargest(hours_needed).index

    def green_share(pick):
        return groups.apply(pick).loc[complete]

    table = pd.DataFrame({
        "plug_in": green_share(lambda g: g.sort_values("Start date").head(hours_needed)["share_actual"].mean()),
        "fixed_schedule": green_share(lambda g: g[g["hour"].isin(best_hours)]["share_actual"].mean()),
        "official_guided": green_share(lambda g: g.nlargest(hours_needed, "pred_official")["share_actual"].mean()),
        "model_guided": green_share(lambda g: g.nlargest(hours_needed, "pred_gradient_boosting")["share_actual"].mean()),
        "perfect_foresight": green_share(lambda g: g.nlargest(hours_needed, "share_actual")["share_actual"].mean()),
    })
    return table, sorted(int(x) for x in best_hours)


def run_simulations(preds, data, cfg):
    tables, summary = {}, {}
    for window in cfg["simulation"]:
        table, hours = simulate(preds, data, cfg, window["start_hour"], window["end_hour"],
                                window["hours_needed"])
        label = (f"{window['name'].capitalize()} {window['start_hour']:02d}:00-"
                 f"{window['end_hour']:02d}:00, {window['hours_needed']} h needed")
        tables[window["name"]] = table
        summary[label] = table.mean()
        print(f"  {label}: {len(table)} days, fixed schedule hours {hours}")
    return tables, pd.DataFrame(summary)
