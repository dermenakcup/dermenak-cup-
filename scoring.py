def score_prediction(pred_home, pred_away, real_home, real_away):
    if pred_home == real_home and pred_away == real_away:
        return 10
    pred_result = (pred_home > pred_away) - (pred_home < pred_away)
    real_result = (real_home > real_away) - (real_home < real_away)
    if pred_result == 0 and real_result == 0:
        return 7
    if pred_result == real_result and (pred_home - pred_away) == (real_home - real_away):
        return 7
    if pred_result == real_result:
        return 5
    return 2
