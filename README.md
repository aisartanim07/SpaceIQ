# SpaceIQ · Workplace planning

[**Try the live demo**](https://spaceiq-workplace-planner.broadpika128.chatgpt.site) &nbsp; · &nbsp; [Explore the code](docs/guide.md) &nbsp; · &nbsp; [Sample attendance CSV](data/demo_attendance.csv)

**Could a hybrid office give up one floor at renewal?** A simple 50% attendance assumption suggests that three floors are enough for a 500-person office. In the Chennai simulation, the weekday forecast puts 336 people in the office on Wednesday. With just 300 seats, 36 people would have nowhere to sit, even before setting aside reserve desks.

![Chennai simulation. The manual target is 275 desks and the Wednesday forecast is 370. Three floors hold 300 desks.](docs/desk-demand.svg)

SpaceIQ combines a five-weekday attendance forecast, a whole-floor cost comparison and a separate machine learning study of room occupancy. The Python dashboard uses **Streamlit, pandas, scikit-learn, SQLite and ReportLab**.

## Try the three scenarios

Open **Decision brief** and use the office selector to change the assumptions. Each example starts with a 10% reserve.

| Simulated office | Forecast peak | Desks needed | Existing desks | What changes at renewal? |
| --- | ---: | ---: | ---: | --- |
| Chennai | 336 | 370 | 400 | Keep all four floors. |
| Bengaluru | 255 | 281 | 370 | Floor 4 can be released. Keeping 310 desks could reduce monthly rent by ₹3,25,000. |
| Hyderabad | 224 | 247 | 230 | All 224 people fit. The reserve falls short by 17 desks. |

Attendance histories, capacities and rents are fictional. Example reductions assume whole floors can be given up at renewal without fees, taxes or relocation costs. A single five-day forecast cannot establish long-term lease needs.

## How the models work

### Forecasting attendance

A linear regression with one indicator per weekday and no intercept learns each weekday’s mean peak headcount. The last ten dates are held out for evaluation, then the model is fitted again on all dates for the forecast. For the Chennai example, the weekday model missed by **12.2 people per day** on average. A baseline that predicted the same overall training mean every day missed by **48.2**. This simulated series has a weekday pattern by design.

The planner rounds up the reserve and checks every combination of up to eight floors. It chooses the lowest monthly rent that fits the desk target. If no combination fits, it reports missing seats and missing reserve desks separately. These calculations are deterministic.

### Detecting room occupancy

The independent room study uses 10,129 real sensor readings. December 2017 supplies 8,084 training observations. January 2018 supplies 2,045 test observations, including 294 occupied samples. Headcount is used only to define the target. The time split keeps observations from later dates out of training.

| Method | Accuracy | Occupied recall | Precision | Missed occupied | False alarms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Motion rule | 97.02% | 79.93% | 99.16% | 59 | 2 |
| Decision tree with light | 91.00% | 37.41% | 100.00% | 184 | 0 |
| Decision tree without light | 98.29% | 95.58% | 92.74% | 13 | 22 |

Removing light improved recall on this split. The median light level in occupied samples fell from 90.5 to 25.375 lux across the two months. Compared with the motion rule, the tree without light missed **46 fewer occupied samples** and produced **20 more false alarms**. Both trees were compared on the same test period. Validating on a second room would help determine whether this result generalizes.

## Run the Python app

On macOS, open the project folder in VS Code and run the following command in its terminal.

```bash
bash start.sh
```

The launcher creates a virtual environment, installs dependencies, generates the SQLite database and reports, and opens [the local dashboard](http://127.0.0.1:8503). Keep the terminal open. Use **Control + C** to stop. No API keys or hardware are needed.

For a manual installation, use Python 3.12–3.14 in a virtual environment.

```bash
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run app.py
```

After running the Mac launcher, use `.venv/bin/python -m unittest -v` to run the tests. See the [walkthrough](docs/guide.md) for SQLite queries, model training, input validation and the code map.

## Data and deployment

- **Attendance forecast** accepts CSVs with just `date` and `peak_people`. Include 30–5,000 unique weekdays, with all five weekdays represented before the final ten dates. Use anonymized daily counts. Keep any private records outside the repository.
- **Live demo** runs in the browser. It evaluates decision trees exported from the Python experiment and computes the equivalent weekday averages locally. This repository contains the original Python application. Updating GitHub does not update the separately hosted browser demo.
- **Optional Streamlit deployment** uses `app.py` at the repository root, branch `main` and the included `requirements.txt`. See the [Community Cloud instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Dataset credit

Singh, A. & Chaudhari, S. (2018). [Room Occupancy Estimation](https://doi.org/10.24432/C5P605). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The bundled source CSV is unchanged. Derived data includes sensor averages, a motion flag, occupancy labels, hourly aggregates and predictions. The test room held zero to three people. Its readings are separate from the simulated office histories.
