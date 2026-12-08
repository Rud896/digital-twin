"""
report_text1.py -- front matter text, Chapter 1, Chapter 2 and Chapter 3 of the
minor-project report.

Blocks are plain tuples so that the DOCX and PDF renderers can share them:
    ("h2", "1.1 Motivation")
    ("p", "text with I_{phys} and r^{1/n} markup")
    ("bul", ["first", "second"])
    ("eq", "η_{v} = 1 − C (r^{1/n} − 1)", "(3.2)")
    ("fig", "fig_data.png", "caption", 5.6)
    ("tab", "caption", [header], [[cells]], [widths in inches])
Markup: _{...} becomes a subscript, ^{...} a superscript.
"""

TITLE = "Digital Twin of a Reciprocating Air Compressor for Condition Monitoring and Energy Assessment"

STUDENTS = [
    ("Gaurav Upadhyay", "2023UME1923"),
    ("Rudraksh Pratap Singh", "2023UME1925"),
    ("Adarsh Singh", "2023UME1913"),
    ("Shanky Malewar", "2023UME1662"),
]

SUPERVISOR = "Dr. Preeti Gulia"
COSUPERVISOR = "Dr. Gunjan Soni"
DEPARTMENT = "Department of Mechanical Engineering"
INSTITUTE = "Malaviya National Institute of Technology Jaipur"
PLACE = "Jaipur-302017, India"
MONTH = "December 2026"

ACKNOWLEDGEMENT = [
    "We record our sincere thanks to our supervisor, Dr. Preeti Gulia, Assistant Professor, "
    "Department of Mechanical Engineering, for the direction she gave this project from the first "
    "review to the final draft. Her insistence on validating a model before trusting it shaped the "
    "way the work was planned, and her comments on the early results saved us from reporting "
    "numbers that the data could not support.",
    "We are grateful to Dr. Gunjan Soni, Assistant Professor and co-supervisor, for his help with the "
    "thermodynamic formulation and "
    "for the long discussions on what a compressor model should and should not be asked to do. "
    "We also thank the faculty and staff of the Department of Mechanical Engineering for the "
    "laboratory access and the computing facilities used for the training runs, and the Department "
    "of Computer Science and Engineering for allowing the use of the departmental server during "
    "the final week of experiments.",
    "The data used in this report were collected by the Metro de Porto and published as the "
    "MetroPT-3 and MetroPT-2 datasets by Davari et al. and by Veloso et al. Without those open "
    "records this study would have had no physical machine behind it, and we acknowledge the "
    "effort that went into collecting and releasing them.",
    "Finally, we thank our families and classmates for their patience during the months when the "
    "work took precedence over everything else.",
]

ABSTRACT = " ".join((
    "Air compressors are among the largest electrical loads in an industrial facility, and on a "
    "metro train the air production unit is a single point of failure for the braking and door "
    "systems. This report describes a digital twin of the air production unit of a metro train, "
    "built on the open MetroPT-3 record: 1.52 million samples at ten-second resolution from "
    "February to September 2020, including four operator-reported air leaks. The twin combines a "
    "first-principles model of a single-stage reciprocating compressor, calibrated on one month of "
    "normal operation, with a gradient-boosted model that learns the residual between the physical "
    "estimate and the measurement. On the held-out months the hybrid reduces the mean absolute "
    "error of motor current from 0.260 A to 0.054 A, a 79 % reduction over the physics-only model "
    "and 83 % over a purely data-driven model trained on the same inputs; the coefficient of "
    "determination rises from 0.959 to 0.986. Oil temperature, which the physical model cannot "
    "extrapolate across seasons, is predicted to 4.12 °C against 26.5 °C for the physical model "
    "alone. A health index built from the leak, duty, thermal and electrical terms stays above the "
    "service threshold 100 % of the time in normal operation and falls below it during 95.1 % of "
    "the windows inside reported failures, giving between 11.6 and 14 days of warning. The same "
    "pipeline is then applied to a second, unrelated compressor (MetroPT-2) to measure how much "
    "commissioning data a new machine needs. Over fifteen paired replications, and with equal "
    "model capacity, the transferred twin is 8 to 12 % more accurate on the running windows at "
    "every budget below a week (0.299 against 0.340 A at half a day, p = 0.015), which is a 35 to "
    "40 % saving in commissioning data at equal accuracy; the advantage has closed by a week and "
    "the idle-dominated overall error favours the scratch model at one and two days. A cost "
    "model built on the same thermodynamics gives the annual energy, leakage and maintenance cost "
    "of the machine and the sensitivity of that cost to discharge pressure, intake temperature and "
    "leak repair. The work closes with the limitations of the study: one labelled failure type, "
    "nameplate electrical assumptions and a health index calibrated on a single machine.",
))

CHAPTER1 = [
    ("h1", "Chapter 1", "Introduction"),
    ("h2", "1.1 Background"),
    ("p", "Compressed air is used in almost every industrial plant for actuation, cleaning, "
          "pneumatic conveying and tooling, and it is an expensive utility to produce. A "
          "reciprocating compressor converts electrical energy into pressure and flow through a "
          "mechanical cycle, and a large fraction of the input energy leaves the machine as heat in "
          "the aftercooler, the oil circuit and the cylinder walls. Because the machine is usually "
          "sized for the peak demand of the plant and runs on load/unload control, it spends much of "
          "its life either idling or cycling, which is where a large part of the inefficiency of a "
          "compressed-air system is created."),
    ("p", "On a railway train the same machine appears as the air production unit (APU). It supplies "
          "the pneumatic brake, the door actuators, the suspension levelling and the sanding system, "
          "so its availability is tied directly to the availability of the train. The APU on a metro "
          "unit is instrumented by the train management system, and the resulting log is a record of "
          "pressure, current, temperature and controller state at a sampling interval of a few "
          "seconds. That log is rich enough to describe how the machine behaves, but it does not by "
          "itself say why the behaviour changed, how much energy a leak is wasting, or when a "
          "service intervention should be scheduled."),
    ("p", "Three failure modes dominate the operation of this class of machine. Air leaks in the "
          "distribution network, the couplings and the valves make the compressor run longer for the "
          "same delivered air and are the most common maintenance item in any plant. Valve wear and "
          "ring wear reduce volumetric and mechanical efficiency gradually, so the loss is visible "
          "only in the trend of current, discharge temperature and cycle time. In dynamic machines "
          "the same operating point can become unstable, with rotating stall and surge producing "
          "pressure oscillations and flow reversal that load the impeller and the bearings far beyond "
          "their design values. A monitoring system therefore has to work with slow drifts and with "
          "the occasional excursion, and it has to do so without a large set of labelled faults."),
    ("p", "Digital twins have become the standard answer to this problem in the literature. A twin is "
          "a model that is kept aligned with a physical asset by measurement, so that it can be "
          "interrogated for states that are not measured and for scenarios that have not been run. "
          "The difficulty is not the idea but the calibration: a first-principles compressor model "
          "has dozens of parameters, most of which cannot be measured in service, and a purely "
          "data-driven model has no way of behaving sensibly outside the range of its training data. "
          "The work reported here takes the position that the useful compromise is a physical model "
          "with very few calibrated constants, corrected by a learned term that is trained on the "
          "residual rather than on the target itself."),
    ("h2", "1.2 Motivation"),
    ("p", "The immediate motivation for this project came from the gap between the data that is "
          "available on a modern train and the models that are normally applied to it. The "
          "MetroPT-3 record contains 1.52 million samples at ten-second resolution over seven "
          "months, with four operator-confirmed air-leak failures, and it is public. A student "
          "project can therefore work on a real machine, with real faults and a real seasonal "
          "excursion, instead of on a simulation. What such a record does not provide is a physical "
          "description of the machine, the electrical quantities needed to convert current into "
          "power, or any measurement of delivered air. Those have to be reconstructed, and the way "
          "they are reconstructed determines whether the results mean anything."),
    ("p", "The reviewed literature shows that accurate twins of reciprocating and centrifugal "
          "compressors can be built with physics-informed neural networks, surrogate models or "
          "calibrated thermodynamic models, and that the reported accuracy is usually high on the "
          "machine the model was built for. Three questions are answered much less often. How much "
          "data does a new machine need before the twin is useful? Does the twin remain useful on a "
          "second, different machine? And what does the accuracy of the model imply for the "
          "decisions it is used to support, namely maintenance scheduling and energy cost? These "
          "questions are the practical content of a deployment, and they are the questions this "
          "project set out to answer with the data at hand."),
    ("p", "A second motivation is methodological. Compressor data are non-stationary in a way that is "
          "easy to miss: the first month of the record is almost idle, the summer months are hot and "
          "heavily used, and the failure windows are short. A model validated on a random split of "
          "such a record will look better than it is, because neighbouring windows from the same day "
          "appear in both the training and the test set. Most of the negative results reported in "
          "this work, including a transfer experiment that initially appeared to show no benefit, "
          "come from splits that were too optimistic. Reporting them is part of the contribution."),
    ("h2", "1.3 Problem statement"),
    ("p", "The problem addressed here is the construction of a compressor twin that is physically "
          "interpretable, accurate enough to support maintenance and energy decisions, and honest "
          "about the uncertainty of its own extrapolation, using only the signals that a train APU "
          "actually logs. In practical terms the twin must predict motor current and oil temperature "
          "from pressure, flow-related and controller signals, convert the prediction into a health "
          "index that responds to a leaking machine, and price the energy that the machine consumes. "
          "It must also be possible to move the model to a second compressor and to say, with "
          "evidence, how much data that move requires."),
    ("h2", "1.4 Objectives"),
    ("p", "The objectives of the project follow directly from the problem statement and are listed "
          "in the order in which they were executed."),
    ("bul", [
        "To build a reproducible pipeline that converts the raw ten-second log into labelled "
        "five-minute analysis windows with a leakage-safe split between training and test periods.",
        "To formulate and calibrate a first-principles model of the reciprocating compressor that "
        "predicts motor current, discharge temperature and oil temperature from the logged signals.",
        "To add a learned correction to the physical estimate and to compare the combined model with "
        "the physics-only and the purely data-driven alternatives on the same held-out period.",
        "To derive a health index and a maintenance schedule from the twin, and to validate the "
        "index against the four reported failures.",
        "To quantify the transferability of the approach by applying the trained twin to a second, "
        "unrelated compressor and measuring the accuracy obtained as a function of the amount of "
        "commissioning data.",
    ]),
    ("h2", "1.5 Scope and limitations"),
    ("p", "The scope of the work is deliberately narrow. Only two targets are modelled, motor "
          "current and oil temperature, because these are the quantities that are both logged and "
          "meaningful for health and energy. The machine is treated as a single-stage reciprocating "
          "compressor with fixed geometry taken from the nameplate; the internal pressure-volume "
          "cycle is not resolved, and vibration, valve lift and instantaneous torque are outside the "
          "scope. The electrical side is represented by one lumped gain, since voltage and power "
          "factor are not logged. Failures are limited to the four air leaks reported by the "
          "operator, so the health index is calibrated for leakage and not for bearing or valve "
          "failure. The energy model uses a tariff and an operating schedule rather than metered "
          "billing data."),
    ("h2", "1.6 Organisation of the report"),
    ("p", "Chapter 2 reviews the literature on compressor digital twins, physics-informed and "
          "surrogate modelling, condition monitoring, energy assessment and transfer learning, and "
          "closes with the research gap and the objectives. Chapter 3 describes the machine, the "
          "data, the physical model and its calibration, the hybrid correction, the health index, "
          "the cost model, the transfer protocol and the software that implements them. Chapter 4 "
          "presents the results, with the accuracy of each model, the importance of each input, the "
          "tuning study, the detection performance on the four leaks, the energy and cost figures "
          "and the transfer results, followed by a discussion of what the numbers do and do not "
          "establish. Chapter 5 states the conclusions and Chapter 6 the future scope. The "
          "bibliography lists the sources cited in the text."),
]

CHAPTER2 = [
    ("h1", "Chapter 2", "Literature Review"),
    ("h2", "2.1 Introduction"),
    ("p", "The literature relevant to this project falls into five groups: digital twins of "
          "compressor systems, physics-informed and surrogate models of compressor performance, "
          "condition monitoring and health assessment, energy and cost assessment of compressed-air "
          "systems, and transfer learning. A sixth group, the public datasets that make work of this "
          "kind possible, is discussed separately because the choice of dataset determines what can "
          "be validated. The review is summarised in Table 2.1 and closes with the gap that this "
          "project addresses."),
    ("h2", "2.2 Digital twins of compressor systems"),
    ("p", "Lu et al. [1] build a digital twin of a reciprocating air compressor around a "
          "physics-informed long short-term memory network. The physical relations enter the loss "
          "function as a penalty term, together with a smoothness regulariser, and the resulting "
          "surrogate reaches an average coefficient of determination of 0.984 while remaining "
          "interpretable in the sense that its outputs respect the expected monotonic behaviour of "
          "pressure and flow. The paper is important for this project because it demonstrates that a "
          "data-driven model constrained by thermodynamics can replace an expensive simulation "
          "without losing accuracy. Its validation, however, is confined to the machine that "
          "produced the training data."),
    ("p", "Yang et al. [2] approach the same problem from the surrogate side. They compare several "
          "surrogate models of compressor characteristics, combine them with optimisation "
          "algorithms, and show that a weighted hybrid of surrogates predicts pressure ratio and "
          "efficiency better than any single model. The result supports the idea of combining models "
          "rather than choosing one, which is the same logic used in the residual correction of this "
          "work, although the combination there is over model families rather than over physics and "
          "data."),
    ("p", "Serena and Bakken [3] extend the twin from the compressor alone to the compressor and its "
          "system, and evaluate performance prediction across a wide range of flow and operating "
          "conditions. Their result is a reminder that a machine model validated at the design point "
          "may not hold at part load, which matters for a load/unload machine that spends much of "
          "its time away from the design point. Su and Chen [4] apply a modular dynamic system "
          "Greitzer model to a series compressor system and couple it with a short-time Fourier "
          "transform and a convolutional network for abnormal-state recognition. They report mean "
          "errors of 1.88 % and 0.67 % on inlet and outlet pressure and 3.72 % on mass flow, and "
          "detect surge from the spectral signature. Their work is the closest to a complete twin in "
          "the reviewed set, and it is also the only one that reports abnormal-state recognition."),
    ("h2", "2.3 Physics-informed and surrogate modelling"),
    ("p", "The choice between a physical and a learned model is usually presented as a trade-off "
          "between interpretability and accuracy. The reviewed work suggests that the trade-off is "
          "softer than that. Hujare et al. [6] use several machine-learning models to verify "
          "MATLAB-based simulations of single-stage and multistage reciprocating compressors, "
          "comparing pressure-volume behaviour, discharge temperature and volumetric efficiency. "
          "Their conclusion, that the simulated and measured characteristics agree once the models "
          "are corrected, is the same conclusion reached here from the opposite direction: the "
          "physics is right in form and wrong in level."),
    ("p", "For a machine of the size considered in this report the dominant physical effects are "
          "well known. Volumetric efficiency falls with pressure ratio because of clearance "
          "re-expansion, mass flow follows from swept volume and density, indicated work follows "
          "from the isentropic head divided by the indicated efficiency, and the electrical input "
          "follows from the shaft power divided by the mechanical, motor and drive efficiencies. "
          "What is not known is the value of these efficiencies for a particular worn machine, and "
          "that is precisely the part a learned correction can supply. The residual learning "
          "formulation used in this report follows this logic: the network or the ensemble is asked "
          "to model only the difference between the physical estimate and the measurement, so it "
          "cannot contradict thermodynamics where data are sparse."),
    ("h2", "2.4 Condition monitoring and health assessment"),
    ("p", "Kumar [5] reviews condition monitoring of compressors and notes that the field has moved "
          "from threshold alarms on individual sensors to models that combine several indicators, "
          "and proposes a continuous-learning framework in which the monitoring model is updated as "
          "the machine ages. The review also identifies the practical obstacle that limits most "
          "industrial deployments: labelled failures are rare, so supervised health models are "
          "difficult to train and are usually replaced by unsupervised anomaly scores whose "
          "thresholds are set by experience."),
    ("p", "Hou et al. [8] build a health state assessment for an air compressor with a stacking "
          "ensemble of learners and report improved classification over single models. The approach "
          "is representative of a large body of work in which the health index is learned directly "
          "from features. The alternative used in this report, a physically weighted index whose "
          "terms have units and meaning, is less flexible but can be checked component by component, "
          "which matters when the index has to justify a maintenance decision."),
    ("h2", "2.5 Energy and cost assessment"),
    ("p", "Sikibi et al. [7] couple a cognitive digital twin of an industrial air compressor with "
          "reinforcement learning and report reductions in energy consumption in a simulated "
          "multi-compressor plant. Their work illustrates the value of a twin as a sandbox: the "
          "control policy is learned against the model before it is applied to the plant, which is "
          "only defensible if the model reproduces the plant's part-load behaviour. The energy part "
          "of the present work is simpler in ambition. It does not optimise control; it prices the "
          "operating point that the machine actually runs at, separating the useful air, the leakage "
          "and the unload losses, so that the effect of a maintenance action on cost can be stated "
          "in the same units as the maintenance action itself."),
    ("h2", "2.6 Transfer learning"),
    ("p", "Transfer learning is the set of methods that reuse knowledge from a source task or domain "
          "in a target one [11]. Zhuang et al. [12] organise the field into instance-based, "
          "feature-based, parameter-based and relational approaches, and note that the practical "
          "question is almost always how much target data is required for the transfer to pay. In "
          "the compressor context the source and target differ in geometry, wear state and "
          "instrumentation, so parameter-based transfer, in which the shared structure is retained "
          "and a small number of parameters are re-estimated, is the natural choice. The physical "
          "core of the twin is such a shared structure; the calibrated gain and the residual model "
          "are the parameters that must be re-estimated for a new machine."),
    ("h2", "2.7 Public datasets"),
    ("p", "Davari et al. [9] published the MetroPT-3 record used in this report, together with a "
          "predictive-maintenance study based on anomaly detection with deep learning [13]. The "
          "record comes from the air production unit of a metro train in Porto and contains fifteen "
          "channels at ten-second resolution over seven months, with four air-leak failures "
          "confirmed by the operator. The companion MetroPT-2 record [10] comes from a different "
          "train and a different unit, logged in 2022 at one-second resolution, and is used here as "
          "the transfer target. The existence of two records from the same class of machine but "
          "different instances is what makes the transfer experiment of this report possible at all."),
    ("h2", "2.8 Summary of reviewed work"),
    ("p", "Table 2.1 summarises the reviewed papers with their contribution and the limitation that "
          "is relevant to this project."),
    ("tab", "Summary of the reviewed literature and the gap left by each study.",
     ["Ref.", "Author(s)", "Year", "Contribution", "Limitation for this work"],
     [["[1]", "Lu et al.", "2024", "Physics-informed LSTM surrogate of a reciprocating compressor "
       "twin, R² 0.98", "Validated on the training machine only"],
      ["[2]", "Yang et al.", "2025", "Hybrid of surrogate models for pressure ratio and efficiency",
       "No health or energy output; no fault validation"],
      ["[3]", "Serena and Bakken", "2025", "Compressor-system twin across a wide operating range",
       "Requires a detailed system model; steady-state"],
      ["[4]", "Su and Chen", "2025", "Greitzer twin with STFT-CNN surge recognition",
       "Simulation-heavy; single machine class"],
      ["[5]", "Kumar", "2025", "Review of compressor condition monitoring; adaptation framework",
       "No quantitative data-budget guidance"],
      ["[6]", "Hujare et al.", "2025", "ML verification of compressor PV and efficiency models",
       "Performance only; no degradation or health"],
      ["[7]", "Sikibi et al.", "2025", "Cognitive twin with reinforcement learning for energy",
       "Simulated plant; no measured validation"],
      ["[8]", "Hou et al.", "2025", "Stacking-ensemble health assessment of an air compressor",
       "Learned index, not decomposable into physical terms"],
      ["[9], [10]", "Davari et al.", "2021, 2022", "MetroPT-3 and MetroPT-2 open records",
       "Four labelled leaks; no voltage or delivered flow"]],
     [0.55, 1.15, 0.55, 2.55, 2.20]),
    ("h2", "2.9 Research gap"),
    ("p", "Four gaps follow from the reviewed work, and each is addressed in the chapters that "
          "follow."),
    ("bul", [
        "No published twin states the amount of commissioning data a new machine needs. Accuracy is "
        "reported for the machine that was modelled, not as a function of the data budget [1]–[4].",
        "Cross-machine validation is rare. Each twin is tuned and tested on its own unit, so reuse on "
        "a second compressor of the same class remains an assumption rather than a measurement "
        "[3], [4].",
        "The improvement over a physics-only baseline is seldom reported, which makes published "
        "accuracies difficult to compare across papers and datasets [1], [2].",
        "Accuracy, health and energy are validated separately. A single pipeline in which the same "
        "model supports an accuracy claim, a maintenance decision and a cost estimate is uncommon "
        "[5]–[8].",
    ]),
    ("h2", "2.10 Objectives of the present work"),
    ("p", "In the light of these gaps the objectives are restated in their final form. The work aims "
          "to: (i) build a leakage-safe pipeline from the raw log to labelled windows; (ii) calibrate "
          "a physical model of the machine with a small number of constants; (iii) correct that model "
          "with a learned residual and compare it with the physics-only and data-only alternatives; "
          "(iv) validate the resulting health index against the four reported leaks and derive a "
          "maintenance schedule; (v) price the machine's energy and cost; and (vi) measure how the "
          "twin transfers to a second compressor as a function of commissioning data."),
]

CHAPTER3 = [
    ("h1", "Chapter 3", "System Description and Methodology"),
    ("h2", "3.1 The machine and its instrumentation"),
    ("p", "The machine is the air production unit of a metro train, a motor-driven single-stage "
          "reciprocating compressor with a 250-litre receiver, a displacement of 0.45 litre per "
          "revolution and a rated speed of 1450 rpm. The nameplate free-air delivery is 0.47 m³/min "
          "at 9 bar(g), which is consistent with the swept volume and an overall volumetric "
          "efficiency of about 0.72. The unit is controlled by a pressure switch with a load set "
          "point of 8.2 bar(g) and an unload set point of 10.0 bar(g); the motor stops above "
          "10.3 bar(g) and restarts at 9.0 bar(g). The electrical supply is 400 V three-phase with a "
          "nameplate power factor of 0.86. These values are collected in Table 3.2 and are used "
          "unchanged throughout the study."),
    ("p", "The logged signals are the ones a train actually records: discharge pressure at the "
          "compressor outlet (TP2), pressure in the three receiver tanks, panel pressure (TP3), "
          "motor current, oil temperature, the state of the pressure switch, the load/unload digital "
          "signal, the air pulse count, and a set of alarm and status bits. Voltage, power factor, "
          "ambient temperature and delivered flow are not logged. This is the central practical "
          "constraint of the study: the quantities that would make an energy calculation trivial are "
          "precisely the ones that are missing, and they have to be reconstructed or assumed."),
    ("h2", "3.2 Data acquisition and preparation"),
    ("p", "The MetroPT-3 record contains 1,516,948 rows at ten-second intervals from 1 February 2020 "
          "to 1 September 2020. Four air leaks were reported by the operator, on 18 April, 29–30 "
          "May, 5–7 June and 15 July. The record was processed into five-minute windows, each "
          "described by the statistics of the raw samples it contains and by the state of the "
          "controller during the window. Five minutes was chosen because the underlying log is a "
          "SCADA record at ten-second resolution, not a high-frequency vibration record: a shorter "
          "window would contain only a handful of samples and would suggest a resolution that the "
          "data do not have. The result is 50,782 windows, of which 35.4 % have a load fraction "
          "above 0.05 and 996 fall inside a reported failure."),
    ("p", "The split between training and test data is by time, not at random. February 2020 is used "
          "for training (7,135 windows) because it contains normal operation only, and March to "
          "September is used for testing (43,647 windows). A random split would place windows from "
          "the same day in both sets and would reward the model for interpolating between "
          "neighbours. The time split forces the model to extrapolate into warmer months, higher "
          "duty cycles and the four failures, which is the situation a deployed twin actually "
          "faces. Figure 3.1 shows the number of windows per month together with the loaded share, "
          "which rises from 6 % in February to 27 % in June and falls again in August."),
    ("fig", "fig_data.png", "Windows per month and the share of windows with a load fraction above "
            "0.05. February is the training month; the last bin contains only the first four hours "
            "of September.", 5.7),
    ("p", "Cleaning was kept deliberately simple and is applied identically to every window. Rows in "
          "which the analogue channels are frozen at a constant value for more than ten minutes are "
          "dropped, because they correspond to a communication fault rather than to a steady "
          "machine. Physical ranges are clipped to the sensor ranges in Table 3.1. Ambient "
          "temperature is reconstructed from a seasonal model, since the dataset contains no ambient "
          "sensor; the reconstruction uses the day of the year and a diurnal term and is used only "
          "as an input to the thermal model, where its error is small compared with the oil "
          "temperature range."),
    ("tab", "Signals used from the MetroPT-3 record, with the five-minute statistic that enters the "
            "feature set.",
     ["Signal", "Channel", "Unit", "Range", "Window statistic"],
     [["Discharge pressure", "TP2", "bar(g)", "6 – 11", "mean, ratio to suction"],
      ["Receiver pressure", "Reservoirs", "bar", "7 – 11", "mean, minimum"],
      ["Panel pressure", "TP3", "bar", "0 – 11", "mean"],
      ["Motor current", "Motor_current", "A", "0 – 8.5", "mean, standard deviation"],
      ["Oil temperature", "Oil_temperature", "°C", "45 – 75", "mean, 24-hour mean"],
      ["Load state", "DV_electric", "0 / 1", "—", "load fraction, run fraction"],
      ["Pressure switch", "Pressure_switch", "0 / 1", "—", "mean, transitions"],
      ["Air pulses", "Caudal_impulses", "count", "—", "pulses per minute"],
      ["Alarm bits", "H1, MPG, LPS", "0 / 1", "—", "mean"]],
     [1.45, 1.55, 0.70, 0.80, 1.90]),
    ("h2", "3.3 Feature construction"),
    ("p", "Seventeen features are built for each window. Nine describe the instantaneous state of "
          "the machine (discharge pressure and pressure ratio, receiver pressure and its minimum, "
          "panel pressure, oil temperature, current mean and standard deviation, ambient "
          "temperature). Four describe the duty pattern over the preceding 24 hours (load fraction, "
          "duty cycle, starts per hour and the machine age in days). Two describe the leak "
          "signature (the decay rate of receiver pressure while the machine is unloaded, and the air "
          "pulse rate). The remaining two are the pressure-switch state and the 24-hour mean oil "
          "temperature."),
    ("p", "The leak signature deserves a note because it is the only engineered feature in the set. "
          "When the compressor is unloaded and the receiver is not being fed, the pressure falls at "
          "a rate set by the leakage area and the receiver volume. Fitting a straight line to the "
          "unloaded segments of the window and taking the slope gives a quantity in bar per minute "
          "that responds to a leak within hours and is almost independent of production demand. The "
          "median decay rate over the record is 0.028 bar/min and the 95th percentile is 0.067 "
          "bar/min, so a leak roughly doubles the decay rate."),
    ("h2", "3.4 Physical model"),
    ("p", "The physical model follows the standard reciprocating-compressor relations and is "
          "implemented in a single module so that it can be evaluated for any operating point. The "
          "pressure ratio is formed from gauge pressures,"),
    ("eq", "r = (p_{dis} + p_{atm}) / p_{atm}", "(3.1)"),
    ("p", "with p_{atm} = 1.013 bar. Volumetric efficiency falls with pressure ratio because the gas "
          "trapped in the clearance volume re-expands on the suction stroke:"),
    ("eq", "η_{v} = 1 − C (r^{1/n} − 1)", "(3.2)"),
    ("p", "where C is the clearance ratio and n the polytropic exponent. Mass flow follows from the "
          "swept volume, the speed and the suction density:"),
    ("eq", "ṁ = η_{v} V_{d} (N/60) ρ_{1}", "(3.3)"),
    ("p", "The specific isentropic work for an ideal gas with constant specific heats is"),
    ("eq", "w_{s} = (k/(k−1)) R T_{1} (r^{(k−1)/k} − 1)", "(3.4)"),
    ("p", "and the electrical input follows from the shaft power divided by the chain efficiency:"),
    ("eq", "P = ṁ w_{s} / η_{chain},  η_{chain} = η_{ind} η_{mech} η_{motor} η_{drive}", "(3.5)"),
    ("eq", "I = P·1000 / (√3 V PF)", "(3.6)"),
    ("p", "Discharge temperature is obtained from the polytropic relation"),
    ("eq", "T_{2} = T_{1} r^{(n−1)/n}", "(3.7)"),
    ("p", "and the oil circuit from a lumped energy balance in which the heat generated is "
          "proportional to the electrical input and the heat lost is proportional to the difference "
          "between oil and ambient temperature:"),
    ("eq", "C_{oil} dT/dt = Q_{gen} − UA (T − T_{amb}),  Q_{gen} = α P", "(3.8)"),
    ("p", "Because the machine spends most of its time cycling, a single loaded-state estimate is not "
          "enough. The current is blended between the loaded value I_L, the unloaded value I_U and "
          "the stopped value according to the load fraction l_f and the run fraction r_f of the "
          "window:"),
    ("eq", "I = l_{f} I_{L} + (r_{f} − l_{f}) I_{U} + (1 − r_{f}) I_{off}", "(3.9)"),
    ("p", "The receiver is modelled as a mass balance in which the compressor inflow and the network "
          "demand are the two terms, and the leak is an orifice discharge:"),
    ("eq", "V_{rec} dp/dt = ṁ_{in} − ṁ_{demand} − ṁ_{leak},  ṁ_{leak} = C_{d} A √(k p ρ)", "(3.10)"),
    ("p", "The pressure-switch controller is reproduced as a four-threshold state machine using the "
          "load, unload, stop and restart pressures of Table 3.2. Two quantities in the model are "
          "not taken from the nameplate and are treated as calibration constants: one lumped "
          "electrical gain that absorbs motor, drive and power-factor assumptions, and the two "
          "constants of the oil energy balance. Everything else, including the geometry and the "
          "component efficiencies, is left at its nameplate value so that the calibrated constants "
          "carry a physical reading."),
    ("tab", "Nameplate and geometric parameters of the compressor used in the physical model.",
     ["Parameter", "Symbol", "Value"],
     [["Displacement", "V_{d}", "0.45 L/rev"],
      ["Rated speed", "N", "1450 rpm"],
      ["Clearance ratio", "C", "0.055"],
      ["Polytropic exponent", "n", "1.3"],
      ["Indicated / mechanical efficiency", "η_{ind}, η_{mech}", "0.85, 0.90"],
      ["Motor / drive efficiency", "η_{motor}, η_{drive}", "0.88, 0.96"],
      ["Supply voltage, power factor", "V, PF", "400 V, 0.86"],
      ["Receiver volume", "V_{rec}", "0.25 m³"],
      ["Unloaded power", "P_{U}", "2.05 kW"],
      ["Load / unload pressure", "—", "8.2 / 10.0 bar(g)"],
      ["Stop / restart pressure", "—", "10.3 / 9.0 bar(g)"],
      ["Rated free-air delivery", "—", "0.47 m³/min at 9 bar(g)"]],
     [2.55, 1.55, 2.30]),
    ("h2", "3.5 Calibration"),
    ("p", "Calibration uses February only, and only windows in which the machine is healthy. The "
          "lumped electrical gain is obtained by least squares between the measured and the "
          "calculated current over loaded windows, giving 0.7833. The value is below unity because "
          "the nameplate efficiencies and the assumed power factor together overestimate the "
          "electrical input, which is expected for a machine of this age. The oil balance is fitted "
          "by minimising the one-step prediction error of the oil temperature over the same month, "
          "giving a time constant of 1440 minutes, a heat gain of 12.55 K per kW and an ambient gain "
          "of 0.3. With these three constants fixed, the physical model reproduces February with a "
          "mean absolute error of 24.3 °C on oil temperature before any learned correction, which is "
          "a statement about the seasonal range rather than about the model: February itself is cold "
          "and lightly loaded."),
    ("tab", "Calibrated constants of the physical model, fitted on February 2020 only.",
     ["Constant", "Value", "Physical reading"],
     [["Electrical gain", "0.7833", "motor × drive × power factor, lumped"],
      ["Oil time constant", "1440 min", "24 h thermal inertia of the oil circuit"],
      ["Heat gain", "12.55 K/kW", "temperature rise per kW of electrical input"],
      ["Ambient gain", "0.30", "fraction of ambient temperature felt by the oil"],
      ["Oil base offset", "70.0 K", "reference temperature of the balance"]],
     [1.90, 1.20, 3.30]),
    ("h2", "3.6 Hybrid residual model"),
    ("p", "The learned part of the twin models the residual between the measurement and the physical "
          "estimate, not the target itself. For motor current the residual is y − I_{phys} and for oil "
          "temperature it is y − T_{phys}. Two separate gradient-boosted regression models are fitted, "
          "one per target, using the histogram-based implementation of scikit-learn [14]. The "
          "hyperparameters were selected by the tuning study of Section 4.6 and are listed in Table "
          "3.4. Training uses the same February windows as the calibration, so the comparison "
          "between physics-only, data-only and hybrid models is made on identical information: the "
          "data-only model sees the same seventeen features, and the hybrid sees the same features "
          "plus the physical estimate."),
    ("tab", "Hyperparameters of the two residual models, selected in the tuning study.",
     ["Parameter", "Motor current", "Oil temperature"],
     [["Boosting iterations", "400", "50"],
      ["Learning rate", "0.05", "0.045"],
      ["Maximum depth", "5", "6"],
      ["Maximum leaves", "31 (default)", "31"],
      ["Minimum samples per leaf", "25", "20"],
      ["L2 regularisation", "0.8", "0.1"]],
     [2.40, 1.90, 1.90]),
    ("p", "Two details matter for the honesty of the comparison. First, the residual model is "
          "trained on the same period as the calibration, so no test information leaks into either "
          "component. Second, the model is not allowed to see the fault flag: the leaks are used "
          "only for validation, never as a feature. A model that is told when a fault occurred can "
          "always predict it, and the point of the exercise is to see whether the physical and "
          "statistical description of the machine is sufficient without that label."),
    ("h2", "3.7 Health index"),
    ("p", "The health index combines four dimensionless terms, each of which is a normalised "
          "deviation from the healthy baseline of February. The leak term uses the receiver decay "
          "rate, the duty term uses the 24-hour duty cycle, the thermal term uses the residual "
          "between measured and predicted oil temperature, and the electrical term uses the "
          "absolute deviation between measured and predicted current. Each term is scaled by its "
          "95th percentile in normal operation and clipped at unity, and the terms are combined "
          "with weights chosen from their observed separability:"),
    ("eq", "H = 100 exp(−k Σ w_{i} z_{i}),  k = 0.45", "(3.11)"),
    ("p", "with w = (0.35, 0.35, 0.18, 0.12) for leak, duty, thermal and electrical terms. The "
          "exponential form was preferred to a linear score because it compresses small deviations, "
          "where the index should stay near 100, and expands the region near failure, where the "
          "maintenance decision is taken. Two thresholds are used: 60 for a service recommendation "
          "and 40 for a critical alert. On the healthy month the index has a mean of 93.7 and a 5th "
          "percentile of 81.9, and it never falls below 60, which is the property that makes the "
          "threshold defensible."),
    ("h2", "3.8 Maintenance scheduling"),
    ("p", "The maintenance module converts the health index into a date. It fits an exponential "
          "decay to the recent history of the index and extrapolates to the service threshold; the "
          "time at which the fit crosses 60 is reported as the recommended intervention date, and "
          "the time at which it crosses 40 as the critical date. The same module lists the "
          "component actions implied by the dominant term, so a leak-dominated decline produces a "
          "leak survey and a duty-dominated decline produces a review of the operating schedule. "
          "The projection is deliberately conservative: it is recomputed at every request and it "
          "does not extrapolate beyond thirty days."),
    ("h2", "3.9 Energy and cost model"),
    ("p", "The cost model does not use a nameplate kW. It evaluates the same thermodynamics at the "
          "requested operating point and builds the power from the delivered flow, the part-load "
          "behaviour of a load/unload machine and the leakage share. The loaded and unloaded powers "
          "are computed from the specific power at the operating pressure, the duty is the ratio of "
          "demanded plus leaked air to installed capacity, and the average power is the weighted sum "
          "over loaded, idling and stopped time:"),
    ("eq", "P_{avg} = d P_{L} + (r − d) P_{U} + (1 − r) P_{off}", "(3.12)"),
    ("p", "The idling time is not left free: on this unit the receiver fills after about 1.3 minutes "
          "of idling per loaded minute, after which the motor stops, and that ratio is used to "
          "convert duty into run time. Energy follows from the average power and the operating "
          "hours, cost from the tariff, and carbon from an emission factor. Leakage and unload loss "
          "are reported separately so that the effect of a repair can be priced. The default inputs "
          "are a tariff of USD 0.16 per kWh, 16 operating hours per day, 26 days per month, a "
          "discharge pressure of 9.5 bar(g), an intake temperature of 30 °C, a network demand of "
          "0.30 m³/min, an installed capacity of 0.47 m³/min, a leakage rate of 8 % and a "
          "maintenance cost of USD 480 every 90 days."),
    ("h2", "3.10 Transfer protocol"),
    ("p", "The transfer experiment asks how much data a second machine needs. The source is the twin "
          "trained on MetroPT-3; the target is MetroPT-2, a different train and a different unit "
          "logged between 28 April and 28 July 2022 at one-second resolution. The target record was "
          "processed with the same window builder into 23,504 windows, of which 18.2 % are running "
          "windows and 7,563 form the holdout. Four variants are compared on identical windows: the "
          "physics-only model with the source gain reused, the zero-shot twin with no target data, a "
          "model trained from scratch on the target data, and the twin with its residual layer "
          "fine-tuned on the target data."),
    ("p", "The data fractions are 0.5, 1, 2, 3, 7 and 14 days, sampled uniformly across the target "
          "record so that no season is over-represented. The holdout is built by keeping every third "
          "calendar day out of training, which prevents a model from seeing the same day in both "
          "roles while still covering the whole period. Two adaptation layers were tested and "
          "rejected before the fine-tuning variant was adopted: a two-coefficient affine correction "
          "and a single additive offset. Both performed worse than no adaptation at all, because the "
          "target machine idles at 0.04 A and runs at 4 A, so a global affine map fitted on a "
          "predominantly idle record distorts the loaded windows. This negative result is reported in "
          "Section 4.9 because it changed the design."),
    ("h2", "3.11 Software implementation"),
    ("p", "The twin is implemented in Python. The physical model, the calibration, the window "
          "builder, the health index, the cost model and the transfer study are separate modules "
          "with a single entry point each, so that any result in this report can be regenerated by "
          "running the corresponding script. The service is built with FastAPI [17] and serves both "
          "a JSON API and the dashboard, which is a single-page application in plain JavaScript with "
          "Chart.js. Seven endpoints expose the current state, the time series, the maintenance "
          "schedule, the cost calculation, the scenario simulator, the model card and the workbook "
          "export. Figure 3.2 shows the data flow."),
    ("fig", "fig_arch.png", "Data flow of the twin: the window builder feeds the physical core, the "
            "calibration and the residual model; the outputs feed the health index, the maintenance "
            "schedule and the dashboard.", 5.9),
    ("p", "Two implementation details were forced by the data volume. The workbook export of 50,782 "
          "rows was first written with pandas, which took 42 s and, in one configuration, silently "
          "dropped rows; it was rewritten with xlsxwriter in constant-memory mode and now takes 15 s "
          "for a 9.6 MB file. The dashboard was also packaged as a single portable HTML file with "
          "the model outputs embedded, so that the results can be shown on a machine without Python; "
          "most of the 2.1 MB file is the embedded data, the 30-day replay buffer in particular."),
    ("h2", "3.12 Validation metrics"),
    ("p", "Four metrics are reported for every model and target: mean absolute error, root mean "
          "squared error, the coefficient of determination and the mean absolute percentage error. "
          "The bias is reported as well, because a model can have a small error and a large bias, "
          "and for a health index the sign of the bias matters more than its magnitude."),
    ("eq", "MAE = (1/n) Σ |y_{i} − ŷ_{i}|", "(3.13)"),
    ("eq", "RMSE = √((1/n) Σ (y_{i} − ŷ_{i})²)", "(3.14)"),
    ("eq", "R² = 1 − Σ (y_{i} − ŷ_{i})² / Σ (y_{i} − ȳ)²", "(3.15)"),
    ("p", "All metrics are computed on the same held-out windows, and the running-window subset is "
          "reported separately, because a model that predicts the idle state well can look accurate "
          "while saying nothing about the loaded machine. This distinction turns out to be decisive "
          "for the oil temperature and is discussed in Section 4.4."),
]
