"""
report_text2.py -- Chapter 4, Chapter 5, Chapter 6, the bibliography and the appendix.
"""

CHAPTER4 = [
    ("h1", "Chapter 4", "Results and Discussion"),
    ("h2", "4.1 The physical baseline"),
    ("p", "The calibrated physical model reproduces the held-out months with a mean absolute error "
          "of 0.260 A on motor current, a root mean square error of 0.394 A and a coefficient of "
          "determination of 0.959. The bias is −0.237 A, which is 10.8 % of the mean current over "
          "the test period: the model is not noisy but low, and it is low by a nearly constant "
          "amount. That is the expected signature of a model whose functional form is right and "
          "whose loss level is wrong, and it is exactly the error that the lumped electrical gain "
          "cannot remove on its own, because the gain was fitted on February, when the machine was "
          "cold and lightly loaded."),
    ("p", "The error is not uniform in time. It is smallest in March (0.033 A) and August (0.035 A) "
          "and largest in April (0.081 A), when the duty cycle rose sharply and the seasonal "
          "temperature changed. A model that is calibrated on one month and tested on the next seven "
          "is being asked to extrapolate in operating point as well as in time, and the April "
          "increase is the visible cost of that. The same effect appears, much more strongly, in the "
          "oil temperature and is discussed in Section 4.4."),
    ("h2", "4.2 Hybrid correction of motor current"),
    ("p", "Adding the residual model reduces the mean absolute error from 0.260 A to 0.054 A, a "
          "reduction of 79.2 %, and the root mean square error from 0.394 A to 0.233 A. The "
          "coefficient of determination rises from 0.959 to 0.986 and the mean absolute percentage "
          "error falls from 10.96 % to 4.99 %. The bias falls to +0.022 A, so the systematic "
          "underestimate of the physical model is removed as well as its scatter. A model trained on "
          "the same seventeen features without the physical estimate reaches 0.326 A, which is worse "
          "than physics alone: with one month of training data and a strongly seasonal test set, the "
          "data-driven model cannot represent the operating envelope, and it is the physical term "
          "that supplies the part of the behaviour the data do not cover."),
    ("tab", "Accuracy of the three motor-current models on the held-out period March–September 2020 "
            "(43,647 windows).",
     ["Model", "MAE (A)", "RMSE (A)", "R²", "MAPE (%)", "Bias (A)"],
     [["Physics only", "0.2599", "0.3938", "0.9587", "10.96", "−0.2365"],
      ["ML only", "0.3262", "0.8626", "0.8018", "29.75", "−0.0818"],
      ["Physics + ML", "0.0541", "0.2332", "0.9855", "4.99", "+0.0215"],
      ["Improvement", "79.2 %", "40.8 %", "—", "—", "—"]],
     [1.60, 1.00, 1.00, 0.85, 0.95, 1.00]),
    ("fig", "model_compare.png", "Mean absolute error of the three model variants. Motor current is "
            "in amperes (left) and oil temperature in degrees Celsius (right); the hybrid bar is the "
            "model reported in this chapter.", 5.9),
    ("fig", "fig_parity.png", "Measured against predicted values on the held-out months, motor "
            "current (left) and oil temperature (right). The diagonal is the identity line.", 5.8),
    ("p", "The error curve of the residual model flattens early. Between 50 and 400 boosting "
          "iterations the training error falls from 0.0185 A to 0.0063 A while the test error falls "
          "only from 0.0588 A to 0.0541 A, and between 400 and 900 iterations the test error changes "
          "by 0.0004 A. Four hundred iterations were retained, not because they are optimal to the "
          "third decimal but because beyond that point the model is fitting the training month "
          "rather than the machine. The same behaviour, in a much sharper form, decided the oil "
          "model and is treated in Section 4.6."),
    ("h2", "4.3 Behaviour on loaded windows"),
    ("p", "The headline error is dominated by the idle state, which accounts for most of the windows "
          "and in which the current is nearly constant. Restricting the comparison to windows with a "
          "load fraction above 0.05 gives a different and more useful picture. Physics alone reaches "
          "0.505 A with a coefficient of determination of 0.217; the hybrid reaches 0.346 A with a "
          "coefficient of determination of 0.202. The mean absolute error improves by 32 %, but the "
          "explained variance does not improve at all, because the residual spread inside the loaded "
          "state is large compared with the variance that the model removes."),
    ("tab", "Accuracy on the loaded subset (load fraction above 0.05), where the machine is actually "
            "producing air.",
     ["Target and model", "MAE", "RMSE", "R²", "MAPE (%)"],
     [["Current — physics", "0.5051 A", "0.7793", "0.2166", "40.72"],
      ["Current — hybrid", "0.3455 A", "0.7866", "0.2018", "41.65"],
      ["Oil — physics", "27.70 °C", "29.60", "−12.05", "42.13"],
      ["Oil — hybrid", "8.37 °C", "10.26", "−0.57", "13.02"]],
     [2.10, 1.10, 1.05, 0.95, 1.10]),
    ("p", "This result is reported because it is uncomfortable. A user who reads only the headline "
          "error will conclude that the twin predicts the working machine to within 0.05 A; in fact "
          "it predicts the working machine to within about 0.35 A, and the difference between the "
          "two statements is the duty cycle of the unit. For a maintenance decision the loaded "
          "behaviour matters more, since that is when wear and leakage express themselves, so the "
          "health index uses the loaded residuals rather than the overall ones."),
    ("h2", "4.4 Oil temperature and the limits of extrapolation"),
    ("p", "The oil temperature is the clearest illustration of what a physical model can and cannot "
          "do with one month of calibration. Physics alone gives a mean absolute error of 26.5 °C "
          "and a coefficient of determination of −19.1, which is not a model failure but a "
          "seasonal one: the oil balance was calibrated in February, when the oil sat at 56 °C "
          "against an ambient of about 12 °C, and it was tested in June and July, when the same "
          "machine ran at 67 °C. The learned model, which sees ambient temperature and duty as "
          "inputs, reaches 9.77 °C without any physical term, and the hybrid reaches 4.12 °C, with a "
          "bias of −0.03 °C and a coefficient of determination of 0.18."),
    ("tab", "Accuracy of the three oil-temperature models on the held-out period, with the static and "
            "online variants of the hybrid.",
     ["Model", "MAE (°C)", "RMSE (°C)", "R²", "MAPE (%)", "Bias (°C)"],
     [["Physics only", "26.47", "27.12", "−19.09", "42.62", "+26.47"],
      ["ML only", "9.77", "11.18", "−2.42", "14.77", "−9.34"],
      ["Hybrid, static", "4.41", "5.84", "0.068", "7.02", "−0.61"],
      ["Hybrid, 72 h offset", "4.12", "5.48", "0.180", "6.61", "−0.03"]],
     [1.75, 1.00, 1.00, 0.85, 0.95, 0.95]),
    ("p", "The coefficient of determination of 0.18 deserves an explanation, because it is low for "
          "an error of four degrees. Over the test period the oil temperature varies by only about "
          "ten degrees around 62 °C, and much of that variation is the seasonal ramp that the model "
          "does reproduce. The residual scatter inside a given week is of the same order as the "
          "seasonal variation, so the explained fraction stays small even though the error is small "
          "in absolute terms. For oil temperature the coefficient of determination is a poor summary "
          "and the error in degrees is the honest one."),
    ("fig", "fig_month_error.png", "Held-out error by month for motor current and oil temperature. "
            "The April and June peaks coincide with the change in duty cycle and ambient "
            "temperature.", 5.8),
    ("p", "The static hybrid still carries a small residual bias that grows with the season, so a "
          "slow online correction is applied: the mean error of the previous three days is added to "
          "the prediction, with a 72-hour half-life. The correction is computed from past errors "
          "only, never from the window being predicted, and it moves the error from 4.41 °C to "
          "4.12 °C with an average offset of 0.51 °C. Both variants are reported in Table 4.3 "
          "because the difference is small and the static model is the more defensible of the two "
          "when the twin is deployed without a history. The same idea was tested on motor current "
          "and rejected: the current residual is already unbiased, and adding an offset made it "
          "worse at every half-life tried between three and thirty days."),
    ("h2", "4.5 Which inputs matter"),
    ("p", "Permutation importance on the held-out months shows a strongly concentrated picture. For "
          "motor current the dominant input is the standard deviation of the current within the "
          "window, a proxy for mechanical texture: shuffling it raises the error by 0.040 A, which "
          "is three quarters of the hybrid's total error. Load fraction follows at 0.013 A, then the "
          "pressure-switch state and the receiver statistics at about 0.004 A each. Discharge "
          "pressure contributes 0.0003 A and the pressure ratio nothing at all, which is the "
          "expected result when the physical term already contains the pressure dependence: the "
          "residual model has no reason to relearn thermodynamics."),
    ("tab", "Permutation importance of the leading inputs, expressed as the increase in mean absolute "
            "error when the input is shuffled.",
     ["Input", "Current (A)", "Oil (°C)"],
     [["Current ripple, standard deviation", "0.0399", "0.0642"],
      ["Load fraction", "0.0130", "0.0091"],
      ["Receiver pressure", "0.0031", "0.0295"],
      ["Receiver minimum", "0.0038", "0.0006"],
      ["Pressure switch H1", "0.0043", "−0.0075"],
      ["Air pulse rate", "0.0004", "0.0214"],
      ["Starts per hour", "0.0002", "0.0080"],
      ["Leak decay rate", "0.0002", "0.0070"],
      ["Discharge pressure", "0.0003", "0.0044"],
      ["Pressure ratio, ambient, age", "0.0000", "0.0000"]],
     [3.20, 1.30, 1.30]),
    ("p", "For oil temperature the ordering is different and physically sensible. Current ripple "
          "still leads at 0.064 °C, but receiver pressure (0.030 °C) and air pulse rate (0.021 °C) "
          "follow, both of which describe how hard the machine is working and therefore how much "
          "heat it is putting into the oil. Ambient temperature and machine age are unimportant "
          "after the hybrid correction, which means the learned model has absorbed the seasonal term "
          "that the physical balance could not carry. Eleven of the seventeen inputs change the "
          "prediction by less than 0.002 A, so the feature set could be halved without loss; it is "
          "kept complete because the cost of an extra input at inference time is negligible and the "
          "complete set documents what the twin was allowed to see."),
    ("fig", "factors.png", "Permutation importance for motor current (left, amperes) and oil "
            "temperature (right, degrees Celsius).", 5.9),
    ("h2", "4.6 Tuning study"),
    ("p", "About ninety refits were run to check that the reported hyperparameters are not an "
          "accident of one split. Four sweeps were made: boosting iterations, tree depth, the "
          "fraction of the training month used, and the position of the train/test boundary. The "
          "results are summarised in Figure 4.5 and discussed below."),
    ("fig", "tuning_grid.png", "Tuning sweeps: oil error against boosting iterations, current error "
            "against tree depth, current error against the fraction of the training month used, and "
            "oil error against the position of the train/test boundary.", 6.1),
    ("p", "Tree depth has a clear optimum at five for motor current: depth four and depth six both "
          "cost about 0.001 A, and deeper trees give no further benefit. Boosting iterations show "
          "the opposite behaviour for the two targets. For current the test error is flat beyond "
          "about 200 iterations, but for oil temperature the error is lowest at 50 iterations "
          "(4.41 °C) and rises monotonically to 5.44 °C at 300 and 5.31 °C at 900: with one month "
          "of training data the oil model starts to memorise the month almost immediately, and the "
          "early-stopping point is not a refinement but a requirement. The shipped oil model "
          "therefore uses 50 iterations, which is unusually few and is a direct consequence of the "
          "data budget."),
    ("p", "The training-set sweep answers a practical question. Current error falls from 0.076 A "
          "with 10 % of February to 0.055 A with 40 %, and does not improve beyond that. Forty per "
          "cent of one month, about eleven days of data, is enough for the current model; the rest "
          "of the month adds nothing. The split-date sweep is the least comfortable result of the "
          "study: moving the boundary from 10 February to 1 June changes the oil error from 3.8 °C "
          "to 8.3 °C, because the calendar position of the test period decides how much seasonal "
          "extrapolation the model is asked to perform. Any single number for oil accuracy is "
          "therefore conditional on the split, which is why this report quotes the split with the "
          "number and why the transfer study of Section 4.9 uses a day-interleaved holdout instead."),
    ("h2", "4.7 Health index and leak detection"),
    ("p", "On the healthy training month the index has a mean of 93.7, a fifth percentile of 81.9 "
          "and never falls below the service threshold of 60, so the false-alarm rate on normal "
          "operation is zero. Inside the four reported failures the picture reverses: 95.1 % of the "
          "windows fall below 60, the minimum health inside a failure window is between 17.9 and "
          "19.0, and the index crosses the threshold between 278 and 336 hours before the operator's "
          "report, which is 11.6 to 14 days of warning."),
    ("tab", "Detection performance on the four reported air leaks. Warning time is measured from the "
            "first threshold crossing to the start of the reported failure.",
     ["Failure", "Start", "Duration", "Windows", "Minimum health", "Warning"],
     [["1", "18 Apr 2020", "24 h", "288", "18.9", "278 h"],
      ["2", "29 May 2020", "6.5 h", "79", "18.4", "306 h"],
      ["3", "5 Jun 2020", "52 h", "574", "19.0", "336 h"],
      ["4", "15 Jul 2020", "4.5 h", "55", "17.9", "336 h"]],
     [0.75, 1.35, 1.00, 0.90, 1.30, 1.00]),
    ("fig", "fig_health.png", "Health index over the record. Shaded bands mark the four reported air "
            "leaks; the dashed line is the service threshold of 60.", 5.9),
    ("p", "The monthly summary in Table 4.6 shows that the index is not simply a clock. February, "
          "the training month, sits at 93.7 with a duty cycle of 6.1 %; March falls to 63.2 as the "
          "duty cycle triples; June is the worst month at 51.6, with the highest duty (26.9 %) and "
          "the highest oil temperature (65.7 °C). August recovers to 62.9 although the leak rate is "
          "still high, because the duty cycle falls. The index therefore responds to how the machine "
          "is used as well as to how it has degraded, which is the correct behaviour for a load/unload "
          "machine but also means that a change in service pattern can move the index without any "
          "physical fault."),
    ("tab", "Monthly summary of the record: health index, duty cycle, oil temperature, mean current "
            "and leak decay rate.",
     ["Month", "Health", "Duty (%)", "Oil (°C)", "Current (A)", "Decay (bar/min)"],
     [["Feb 2020", "93.7", "6.1", "56.3", "1.25", "0.020"],
      ["Mar 2020", "63.2", "17.3", "62.1", "2.09", "0.029"],
      ["Apr 2020", "66.3", "18.0", "59.4", "1.87", "0.027"],
      ["May 2020", "64.0", "17.1", "62.2", "2.00", "0.033"],
      ["Jun 2020", "51.6", "26.9", "65.7", "2.73", "0.034"],
      ["Jul 2020", "55.3", "16.0", "67.0", "2.30", "0.044"],
      ["Aug 2020", "62.9", "12.8", "65.1", "2.14", "0.040"]],
     [1.20, 0.90, 0.90, 0.85, 1.05, 1.30]),
    ("p", "The maintenance module converts this into a date. With the index at 51.6 in June and an "
          "exponential decline of the fitted trend, the projected crossing of 60 is within days, and "
          "the recommended action is a leak survey, because the leak term is the dominant "
          "contributor at that point. The projection is deliberately recomputed at every request and "
          "limited to thirty days, since the exponential fit is a local description and not a "
          "prediction of the machine's remaining life in any formal sense."),
    ("h2", "4.8 Energy and cost"),
    ("p", "The cost model was evaluated at the default scenario of Section 3.9. The thermodynamic "
          "calculation gives a pressure ratio of 10.38, a volumetric efficiency of 0.722 and a "
          "specific power of 9.00 kW per m³/min of free air at 9.5 bar(g), which corresponds to a "
          "loaded power of 4.10 kW and an unloaded power of 2.05 kW. With a demand of 0.30 m³/min "
          "and 8 % leakage the duty cycle is 73.8 %, the idling share 26.2 %, and the average power "
          "over the operating day 3.56 kW."),
    ("tab", "Energy and cost of the default operating scenario (tariff USD 0.16/kWh, 16 h/day, "
            "26 days/month, 8 % leakage).",
     ["Quantity", "Value", "Quantity", "Value"],
     [["Pressure ratio", "10.38", "Average power", "3.56 kW"],
      ["Volumetric efficiency", "0.722", "Energy per year", "17,789 kWh"],
      ["Loaded power", "4.10 kW", "Energy cost per year", "USD 2,846"],
      ["Unloaded power", "2.05 kW", "Maintenance per year", "USD 1,947"],
      ["Duty cycle", "73.8 %", "Total cost per year", "USD 4,793"],
      ["Idling share", "26.2 %", "Cost per 1,000 m³", "USD 28.24"],
      ["Leak waste", "USD 308/yr", "Carbon dioxide", "7,472 kg/yr"],
      ["Unload loss", "USD 429/yr", "Cost if leak repaired", "USD 2,538/yr"]],
     [1.75, 1.10, 1.75, 1.10]),
    ("p", "Two sensitivities are worth stating. Reducing the discharge pressure by one bar saves "
          "about USD 199 per year at this duty, and cooling the intake by 10 °C saves about USD 57. "
          "Repairing the leak removes USD 308 of annual energy cost, which is 10.8 % of the energy "
          "bill and is of the same order as the maintenance cost of a single service visit. The "
          "unload loss of USD 429 per year is larger than the leak loss and is the part of the bill "
          "that a control change, rather than a repair, would address."),
    ("p", "These figures belong to the stated scenario and not to the metro unit's own duty. The "
          "record shows a mean duty cycle of 16.3 % and a mean current of 2.06 A, which corresponds "
          "to an average electrical input of about 1.2 kW, roughly a third of the scenario. The "
          "scenario was chosen to represent a continuously operating industrial compressor because "
          "that is the case in which the leakage and unload terms matter, and because the metro unit "
          "spends much of its time stopped. The model is the same in both cases; only the inputs "
          "change."),
    ("p", "The model is delivered as a service rather than as a notebook. The dashboard shown in "
          "Figure 4.7 exposes the live state, the measured and twin time series, the health trend "
          "with the projected service date, the cost calculator and the transfer results, and it can "
          "export the full 50,782-window prediction table as a workbook. Its seven tabs are ordered "
          "by the question they answer: the overview first, and the replay of the logged record "
          "immediately after it, because the process schematic is the quickest way to explain what "
          "the twin is modelling. A dark theme with the same structure is available from the top "
          "bar; it follows the operating system on first visit and then remembers the choice, which "
          "matters because the page is meant to sit on a plant-room screen as well as on a laptop. "
          "The screenshot was taken from the service running against the data used in this report; "
          "the transfer tab is shown because it is the part of the interface that answers the "
          "commissioning question of Section 4.9."),
    ("fig", "ui.png", "The transfer tab of the delivered dashboard: the decision panel, the "
            "replications behind the curve and the paired tests of Section 4.9, for the source and "
            "the target machine.", 5.6),
    ("h2", "4.9 Transfer to a second compressor"),
    ("p", "The transfer experiment is the part of the work that answers the question the literature "
          "leaves open. Applied without any target data, the source twin predicts the second machine "
          "with a mean absolute error of 0.958 A against 1.019 A for the physics-only model, a 6 % "
          "improvement overall but 17.4 % on the running windows (1.225 A against 1.482 A). The "
          "zero-shot coefficient of determination is 0.045, which is low in absolute terms and "
          "expected: the second machine has a different gain, a different duty pattern and a "
          "different instrumentation set, and none of that can be inferred without data."),
    ("p", "With a small amount of target data the picture is different from the one a first "
          "release of this study reported, and the difference is the reason the experiment was "
          "repeated. A single run gave the fine-tune layer no advantage in the first days; that run "
          "used one seed and one held-out third of the record, and its half-day scratch score of "
          "0.238 A sits at the low tail of what repeated sampling produces. The study is therefore "
          "run as three day-interleaved folds crossed with five seeds — 15 paired replications at "
          "every budget, each holding out a different third of the calendar days — and the numbers "
          "below are means with their standard deviations. At half a day the fine-tuned twin "
          "reaches 0.299 ± 0.056 A on running windows against 0.340 ± 0.074 A for a model trained "
          "from scratch on the same windows, and it stays ahead at one, two and three days "
          "(0.239 against 0.265, 0.200 against 0.219, and 0.184 against 0.201 A). The gap closes at "
          "seven days (0.145 against 0.149 A) and does not reopen at two weeks (0.128 against "
          "0.121 A)."),
    ("tab", "Transfer results on MetroPT-2 as a function of the commissioning data used, mean ± "
            "one standard deviation over 15 paired replications. The running-window columns are "
            "the ones that matter for a working machine.",
     ["Data", "Scratch, all", "Transfer, all", "Scratch, running", "Transfer, running"],
     [["0.5 day", "0.307 ± 0.026", "0.321 ± 0.021", "0.340 ± 0.074", "0.299 ± 0.056"],
      ["1 day", "0.267 ± 0.013", "0.279 ± 0.016", "0.265 ± 0.059", "0.239 ± 0.033"],
      ["2 days", "0.234 ± 0.010", "0.238 ± 0.012", "0.219 ± 0.043", "0.200 ± 0.025"],
      ["3 days", "0.224 ± 0.005", "0.221 ± 0.009", "0.201 ± 0.037", "0.184 ± 0.027"],
      ["7 days", "0.197 ± 0.007", "0.193 ± 0.006", "0.149 ± 0.026", "0.145 ± 0.025"],
      ["14 days", "0.175 ± 0.005", "0.173 ± 0.006", "0.121 ± 0.017", "0.128 ± 0.030"]],
     [0.70, 1.32, 1.32, 1.33, 1.33]),
    ("fig", "transfer_curve.png", "Error on the running windows of the second machine against the "
            "amount of commissioning data, for training from scratch and for the transferred twin.",
            5.9),
    ("p", "Figure 4.8 plots the running-window mean with one-standard-deviation bands: the "
          "transferred twin lies below the from-scratch model at every budget below a week, the "
          "bands overlap substantially, and the two curves meet at a week and stay together. The "
          "overlap is why the bands alone cannot settle the question and why the paired tests of "
          "Table 4.9 are needed: the arms share a fold and a seed, so the difficulty of the "
          "held-out days is removed from the comparison."),
    ("p", "Table 4.9 gives that test. The difference is scratch minus transfer on the running "
          "windows, so a positive value favours the transferred twin. The gain is significant at "
          "half a day (0.040 A, 12 % lower error, p = 0.015, d_z = 0.71), at one day (0.025 A, "
          "p = 0.041), at two days (0.020 A, p = 0.027) and at three days (0.017 A, 8 %, p = 0.002, "
          "d_z = 0.97, with transfer better in 14 of the 15 runs). At seven days the difference is "
          "0.005 A and not significant, and here the minimum detectable difference at 80 % power is "
          "0.011 A: the design would have seen an effect the size of the three-day one, so the "
          "absence is evidence that the advantage has closed, not evidence of too few runs. At "
          "fourteen days the detectable difference is 0.016 A (13 %), so the nominal 0.008 A edge "
          "for the scratch arm is not evidence of anything. A Wilcoxon signed-rank test on the same "
          "pairs agrees at half a day, two days and three days; at one day it gives p = 0.073, "
          "which is why that budget is described as marginal."),
    ("tab", "Paired test of the transfer gain on the running windows of MetroPT-2, over the 15 "
            "replications. Difference is scratch minus transfer, so a positive value favours the "
            "transferred twin; d_z is Cohen's effect size for paired data.",
     ["Data", "Difference (A)", "95 % CI", "p", "d_z", "Wins", "Verdict"],
     [["0.5 day", "+0.040 (12 %)", "+0.009 … +0.072", "0.015", "0.71", "10/15", "transfer"],
      ["1 day", "+0.025 (10 %)", "+0.001 … +0.050", "0.041", "0.58", "11/15", "transfer (marginal)"],
      ["2 days", "+0.020 (9 %)", "+0.003 … +0.037", "0.027", "0.64", "11/15", "transfer"],
      ["3 days", "+0.017 (8 %)", "+0.007 … +0.026", "0.002", "0.97", "14/15", "transfer"],
      ["7 days", "+0.005 (3 %)", "−0.003 … +0.013", "0.23", "0.32", "10/15", "no difference"],
      ["14 days", "−0.008 (−6 %)", "−0.019 … +0.004", "0.17", "−0.37", "8/15", "no difference"]],
     [0.70, 1.05, 1.55, 0.70, 0.62, 0.65, 1.13]),
    ("p", "Put in data terms, the gain is real but modest. The running-window accuracy reached by "
          "half a day of transfer is what 0.77 day of scratch training gives; two days of transfer "
          "is worth 3.1 days of scratch and three days is worth 4.3, so the commissioning data "
          "needed for a given accuracy on the working machine falls by roughly 35 to 40 %. That is "
          "a useful saving for a commissioning exercise and it is not the order of magnitude that "
          "the transfer-learning literature tends to imply."),
    ("p", "Two properties of the target record decide how these numbers should be read. First, "
          "the holdout is mostly idle: only 18.0 % of its windows are running, 56.8 % are stopped "
          "and 25.2 % are idle-but-powered, with a mean current of 1.42 A (3.43 A running, 0.10 A "
          "stopped). An overall MAE is therefore dominated by flat near-zero windows, and the "
          "running column is the one that describes the working machine. Second, the source twin "
          "arrives biased: with no target data it averages −0.93 A overall and −1.19 A on running "
          "windows, predicting 2.24 A where the machine draws 3.43 A. The bias is not a scale "
          "error — an affine remap fitted on the holdout itself still only reaches about 1.1 A — so "
          "the fine-tune layer spends part of its capacity undoing a source-machine bias. With "
          "hours of target data it can do that well enough to beat the scratch model on the running "
          "windows, because it starts from a model that already knows the machine class, but not "
          "well enough to beat it on the idle-dominated overall score."),
    ("p", "The choice between the two approaches therefore depends on which error the deployment "
          "is judged by. On the overall record the scratch twin is significantly better at one and "
          "two days (p = 0.010 and 0.025) and transfer is better at seven days (p = 0.022), because "
          "that score is dominated by stopped and idle windows, where the source twin's bias and a "
          "fine-tune layer fitted on mostly idle rows are both liabilities. Transfer learning buys "
          "accuracy on the working machine from hours of data; it does not buy accuracy on an idle "
          "one. A project judged on running-window accuracy should transfer, and a project judged "
          "on whole-record error should log a few days and train from scratch."),
    ("p", "The two adaptation layers that were rejected are as informative as the one that was "
          "kept. A two-coefficient affine correction and a single additive offset both performed "
          "worse than no adaptation at all (1.19 A and 1.13 A respectively, against 0.958 A for the "
          "zero-shot model). The reason is visible in the data: the target machine idles at 0.04 A "
          "and runs at 4 A, so a global linear map fitted on a record in which most windows are idle "
          "compresses the loaded values towards the idle one. The lesson is that the adaptation has "
          "to be applied to the residual layer, which is local, rather than to the output, which is "
          "not. A chronological 70/30 split of the target record produced a similar artefact: the "
          "early months are idle and the later ones are not, so the split measured seasonal drift "
          "and made the transfer appear useless. Both mistakes were found by comparing against a "
          "model trained from scratch on the same windows, which is the control that makes the "
          "experiment meaningful."),
    ("h2", "4.10 Discussion"),
    ("p", "The results support three claims. The first is that a physically grounded residual model "
          "is a better use of a small data budget than either component alone: on motor current it "
          "beats the physical model by 79 % and the purely learned model by 83 %, and on oil "
          "temperature it is the only variant that stays within a few degrees across seasons. The "
          "second is that the accuracy of the twin is limited by the data budget, not by the model "
          "class: the oil model improves with fewer boosting iterations, the current model saturates "
          "at 40 % of one month, and the calibration month determines how well the summer is "
          "predicted. The third is that transfer is not a shortcut for commissioning, but it does "
          "work, modestly and only on the working machine: with equal capacity and 15 paired "
          "replications the transferred twin is 8 to 12 % more accurate on the running windows at "
          "every budget below a week, the advantage has closed by a week, and the idle-dominated "
          "overall error favours the scratch model at one and two days."),
    ("p", "The work also has clear limits, and they should be read together with the numbers. Only "
          "one failure type is labelled, so the health index is calibrated for leakage and its "
          "behaviour on a valve or bearing failure is untested. The electrical side is a single "
          "lumped gain with a nameplate voltage and power factor; a machine with a different supply "
          "would need that gain re-estimated. The oil model's low coefficient of determination "
          "means that its error should be quoted in degrees, not as explained variance. The cost "
          "model prices a scenario, not a metered bill, and the demand, tariff and operating hours "
          "are inputs rather than measurements. Finally, the twin was validated on two machines of "
          "the same class; a screw compressor or a centrifugal machine would need a different "
          "physical core, although the pipeline and the residual formulation would carry over."),
    ("p", "Compared with the reviewed work, the accuracy reached here is in the same range as the "
          "physics-informed surrogate of Lu et al. [1], who report an average coefficient of "
          "determination of 0.98, and the hybrid construction follows the same logic as the model "
          "combination of Yang et al. [2]. What this study adds is the explicit data budget, the "
          "cross-machine measurement and the negative results: the affine adaptation, the "
          "chronological split and the online current offset all failed, and reporting them is more "
          "useful to the next student than another decimal place of accuracy would be."),
]

CHAPTER5 = [
    ("h1", "Chapter 5", "Conclusion"),
    ("p", "This report set out to build a digital twin of a reciprocating air compressor that could "
          "be trusted for two decisions, when to service the machine and what the machine costs to "
          "run, using only the signals that a train air-production unit actually logs. The work "
          "produced a pipeline, a model and a set of measured results, and the results are "
          "consistent across the two targets and the two machines used."),
    ("p", "The physical model, calibrated with three constants on one month of normal operation, "
          "predicts motor current to 0.260 A and reproduces the shape of the machine's behaviour "
          "across the seasons, but it is low by a nearly constant 0.24 A and cannot carry the oil "
          "temperature out of the calibration month. A gradient-boosted residual model trained on "
          "the difference between the measurement and the physical estimate removes both problems: "
          "current error falls to 0.054 A with a coefficient of determination of 0.986, and oil "
          "error falls from 26.5 °C to 4.12 °C with a slow online offset that brings it to within "
          "0.03 °C of unbiased. The comparison with a model trained on the same features without the "
          "physical term (0.326 A) shows that the gain is not simply the gain of using machine "
          "learning; it comes from combining the two."),
    ("p", "The health index derived from the twin separates normal operation from failure without a "
          "single false alarm on the healthy month and with 95.1 % of the windows inside reported "
          "failures below the service threshold. The warning time before the operator's report is "
          "between 11.6 and 14 days, and the dominant term at the point of warning is the leak "
          "term, which is also the term that a maintenance action can address. The cost model prices "
          "the same machine at USD 4,793 per year in the industrial scenario used, of which USD 308 "
          "is leakage and USD 429 is unload loss, and it gives the sensitivity of that cost to "
          "discharge pressure, intake temperature and leak repair."),
    ("p", "The transfer study answers the question that motivated the work. A twin built on one "
          "compressor can be moved to a second, unrelated machine, and with equal model capacity "
          "and 15 paired replications the transferred twin is 8 to 12 % more accurate on the "
          "running windows at every budget below a week — 0.299 against 0.340 A at half a day "
          "(p = 0.015), 0.184 against 0.201 A at three days (p = 0.002) — for a 35 to 40 % saving "
          "in commissioning data at equal accuracy. The advantage has closed by a week (p = 0.23, "
          "with a detectable difference of 0.011 A), and the overall, idle-dominated error favours "
          "the scratch model at one and two days, so the benefit is accuracy on the working machine "
          "rather than a lower error on the whole record. A single run had suggested that transfer "
          "only pays after a week; that conclusion did not survive replication, and the replicated "
          "one is the narrower and better-supported claim."),
    ("p", "Three things did not work and are reported as results. A global affine or offset "
          "adaptation between machines made the prediction worse than no adaptation, because the "
          "target machine's record is dominated by idle windows. A chronological split of the "
          "second record made the transfer appear useless, because it measured seasonal drift "
          "rather than data efficiency. An online offset on motor current degraded a residual that "
          "was already unbiased. Each of these cost time and each changed the design; they are part "
          "of the contribution of the project."),
    ("p", "The main limitation is the evidence base. Four labelled leaks from one machine class, a "
          "nameplate electrical assumption and a cost scenario rather than a metered bill mean that "
          "the twin is validated for what it was tested on and not beyond. Within that boundary, "
          "the work shows that a small, physically constrained model with a learned correction is "
          "enough to turn an ordinary SCADA log into a maintenance and energy tool, and that the "
          "question of how much data a new machine needs can be answered by measurement rather than "
          "by assumption."),
]

CHAPTER6 = [
    ("h1", "Chapter 6", "Future Scope"),
    ("p", "The natural next step is deployment on a physical compressor. The transfer study gives "
          "the procedure and the data budget: mount the logging harness, run the zero-shot twin "
          "from the saved physical core, collect a few days of normal operation — the running-window "
          "gain is established from half a day and has closed by a week — fine-tune the residual "
          "layer only, and validate on held-out days. The open "
          "engineering question is how much of the gain survives a machine whose clearances, "
          "receiver volume and instrumentation differ from the two units used here; the answer "
          "requires hardware, not more analysis of the same records."),
    ("p", "The second direction is failure coverage. The health index is calibrated on air leaks "
          "because those are the labelled events in the record. Valve leakage, ring wear and bearing "
          "degradation express themselves differently, in the pressure-volume loop, in the current "
          "waveform and in vibration, and covering them would require either a machine with those "
          "failures logged or a test rig in which they can be induced. A laboratory compressor with "
          "instrumented valves would allow the index to be extended without waiting for a fleet to "
          "accumulate events."),
    ("p", "The third direction is instrumentation. Voltage, power factor and delivered flow are "
          "assumed in this work and measured in almost no installation. A clamp-on power meter and a "
          "flow element would remove the largest single assumption in the energy calculation and "
          "would also make the electrical term of the health index quantitative rather than "
          "relative. Ambient temperature, reconstructed here from a seasonal model, is a cheap "
          "sensor that would improve the oil model in the same way."),
    ("p", "The fourth direction is control. The twin currently reports what the machine does and "
          "what it costs; it does not choose the operating point. The cost model already exposes the "
          "sensitivity to discharge pressure, intake temperature and leakage, so a supervisory layer "
          "that selects the pressure set point from the predicted demand is a realistic extension, "
          "and the reviewed work on reinforcement learning against a twin [7] shows the shape of "
          "such a study. It should be attempted only after the twin has been validated on the target "
          "machine, because a controller learned against a wrong model is worse than a fixed set "
          "point."),
    ("p", "Finally, the pipeline itself can be generalised. The window builder, the residual "
          "formulation, the health index and the cost model are independent of the compressor type; "
          "only the physical core is specific to a reciprocating machine. Extending the library to a "
          "screw or centrifugal core, and testing the same data-budget question on a third machine, "
          "would turn a single case study into a reusable method for compressor fleets."),
]

BIBLIOGRAPHY = [
    "[1] Y. Lu, Y. Li, G. Fu, Y. Jiang, Y. Huang, J. Zhu and B. Sheng, “The physical information "
    "LSTM surrogate model for establishing a digital twin model of reciprocating air compressors,” "
    "Applied Soft Computing, vol. 167, art. 112309, 2024.",
    "[2] Q. Yang, H. Wang, C. Yang, Y. Wang, D. Hu, B. Wang and B. Duan, “Research on surrogate "
    "models and optimization algorithms of compressor characteristic based on digital twins,” "
    "Journal of Engineering Research, vol. 13, no. 2, pp. 962–974, 2025.",
    "[3] A. Serena and L. E. Bakken, “A compressor–system digital twin for performance prediction "
    "under a wide range of flow and operating conditions,” Chemical Engineering Transactions, "
    "vol. 117, pp. 1033–1038, 2025.",
    "[4] Y. Su and X. Chen, “Real-time simulation and abnormal condition recognition of series "
    "compressor system based on digital twin,” Digital Engineering, vol. 7, art. 100059, 2025.",
    "[5] A. Kumar, “Research overview and prospect in condition monitoring of compressors,” Expert "
    "Systems with Applications, vol. 277, art. 127284, 2025.",
    "[6] P. Hujare, Y. Sanap, P. Ingle, D. Hujare, U. Chavan and V. Atre, “Analysis of compressor "
    "performance using data-driven machine learning techniques,” Journal of Engineering and "
    "Applied Science, vol. 72, art. 170, 2025.",
    "[7] M. Sikibi, T. J. Kunene and L. Tartibu, “AI-driven cognitive digital twin for optimizing "
    "energy efficiency in industrial air compressors,” Technologies, vol. 13, no. 11, art. 519, "
    "2025.",
    "[8] D. Hou, Z. Yang and X. Wang, “Health state assessment of air compressor based on stacking "
    "ensemble learning,” Journal of Mechanical Science and Technology, vol. 39, pp. 7409–7423, "
    "2025.",
    "[9] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-3: Air production unit dataset,” "
    "UCI Machine Learning Repository, 2021, doi: 10.24432/C5CW3B.",
    "[10] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-2: Air production unit "
    "dataset,” Zenodo, 2022, doi: 10.5281/zenodo.7766691.",
    "[11] S. J. Pan and Q. Yang, “A survey on transfer learning,” IEEE Transactions on Knowledge and "
    "Data Engineering, vol. 22, no. 10, pp. 1345–1359, 2010.",
    "[12] F. Zhuang, Z. Qi, K. Duan, D. Xi, Y. Zhu, H. Zhu, H. Xiong and Q. He, “A comprehensive "
    "survey on transfer learning,” Proceedings of the IEEE, vol. 109, no. 1, pp. 43–76, 2021.",
    "[13] N. Davari, B. Veloso, R. P. Ribeiro, P. M. Pereira and J. Gama, “Predictive maintenance "
    "based on anomaly detection using deep learning for air production unit in the railway "
    "industry,” in Proc. IEEE International Conference on Data Science and Advanced Analytics "
    "(DSAA), 2021.",
    "[14] F. Pedregosa, G. Varoquaux, A. Gramfort et al., “Scikit-learn: Machine learning in "
    "Python,” Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.",
    "[15] C. R. Harris, K. J. Millman, S. J. van der Walt et al., “Array programming with NumPy,” "
    "Nature, vol. 585, pp. 357–362, 2020.",
    "[16] W. McKinney, “Data structures for statistical computing in Python,” in Proc. 9th Python in "
    "Science Conference, pp. 56–61, 2010.",
    "[17] S. Ramírez, FastAPI documentation, 2024. [Online]. Available: https://fastapi.tiangolo.com",
]

APPENDIX = [
    ("h1", "Appendix A", "Reproducing the Results"),
    ("p", "Every number in this report is produced by the scripts listed below, in this order. The "
          "pipeline is deterministic apart from the random sampling used to draw the parity plots, "
          "which uses a fixed seed."),
    ("tab", "Structure of the repository and the script that produces each result.",
     ["File or directory", "Purpose"],
     [["backend/physics.py", "first-principles compressor model and nameplate parameters"],
      ["backend/data_prep.py", "raw log to five-minute windows, features and split"],
      ["backend/train.py", "calibration, residual models, health index, input importance"],
      ["backend/transfer.py", "MetroPT-2 windows and the transfer study"],
      ["backend/cost.py", "energy, leakage and maintenance cost model"],
      ["backend/maintenance.py", "health trend to intervention date and work order"],
      ["backend/app.py", "FastAPI service and dashboard hosting"],
      ["frontend/", "dashboard, single-page application"],
      ["scripts/sweep.py", "hyperparameter sweeps of Section 4.6"],
      ["scripts/validate_oil_iters.py", "time-based re-check of the oil iteration count"],
      ["models/metrics.json", "all accuracy tables, factor lists and the monthly summary"],
      ["models/transfer.json", "transfer results by data fraction"],
      ["data/windows_5min.csv", "50,782 analysis windows"],
      ["data/health_timeseries.csv", "twin output and health index per window"]],
     [2.40, 4.00]),
    ("p", "The environment is Python 3.12 with NumPy [15], pandas [16], scikit-learn [14] and "
          "FastAPI [17]. The raw records are downloaded from the UCI repository [9] and from Zenodo "
          "[10]; both are licensed CC BY 4.0. The order of execution is: fetch the data, build the "
          "windows, train and calibrate, run the sweeps, run the transfer study, and start the "
          "service. The workbook export and the portable HTML build are produced by the same service "
          "and are not required for any result in this report."),
]
