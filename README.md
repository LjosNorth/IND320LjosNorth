# IND320LjosNorth Repo
- Version: 4.0
- Author: LjosNorth

:point_up: [This Git Repository](https://github.com/LjosNorth/IND320LjosNorth/tree/main)\
:spider_web: [Streamlit website](https://ind320ljosnorth.streamlit.app/)

### Folder structure:
```bash
.
├── .streamlit
│   └── config.toml
├── data
│   ├── regions
│   │   ├── electricity_areas.*
│   │   ├── precipitation_areas.*
│   │   ├── README.md
│   │   ├── samples
│   │   │   ├── samples_NO*.csv
│   │   │   ├── samples_VASS*.csv
│   │   │   └── weather
│   │   │       ├── NO
│   │   │       ├── NO1 ... NO5
│   │   │       └── VASS1 ... VASS3
│   │   └── state
│   └── reservoirs.csv
├── notebooks
│   ├── Oblig1.ipynb
│   ├── Oblig2.ipynb
│   ├── Oblig3.ipynb
│   └── oblig4.ipynb
├── Oblig
│   ├── Oblig1
│   │   ├── Oblig1.html
│   │   └── Oblig1ScreenCast.mp4
│   ├── Oblig2
│   │   ├── 2026-10-20 ind320Oblig2.mp4
│   │   └── Oblig2.html
│   ├── Oblig3
│   │   └── Oblig3.html
│   └── Oblig4
│       ├── task.txt
│       ├── timezones.md
│       ├── fillings_forecast.md
│       ├── fillings_forecast.py
│       └── remaining_work.md
├── pages
│   ├── home.py
│   ├── mapsPage.py
│   ├── correlation.py
│   ├── plotData.py
│   ├── reservoirAnalysis.py
│   ├── reservoirPred.py
│   ├── transmissionsPlot.py
│   └── weatherAnalysis.py
├── static
│   └── map_style.json
├── utils
│   ├── Analysis.py
│   ├── MapHelper.py
│   ├── areaSelect.py
│   ├── dataLoaders.py
│   ├── fillingsForecast.py
│   ├── fixit.py
│   ├── meteo.py
│   ├── plotTheme.py
│   ├── reservoirsSelect.py
│   └── timezone_check.py
├── CHANGELOG.md
├── pyproject.toml
├── README.md
├── streamlit_app.py
└── uv.lock
```

### Run Locally:
```bash
git clone https://github.com/LjosNorth/IND320LjosNorth.git
cd IND320LjosNorth
uv sync
uv run streamlit run streamlit_app.py
```
^note parts will not function as secrets will not be provided

