# 🏎️ Ferrari Race Intelligence Platform

> **Production-ready F1 analytics platform** for Scuderia Ferrari strategy optimization and telemetry analysis.

Built with real Formula 1 data via **FastF1**, featuring pit stop optimization, tyre degradation modelling, counterfactual scenario simulation, and an interactive **Dash** dashboard.

---

## 📁 Project Structure

```
ferrari_intelligence/
├── main.py                        # CLI entry point
├── config.py                      # Configuration constants
├── requirements.txt               # Python dependencies
├── data/
│   ├── loader.py                  # FastF1 data fetching (cached)
│   └── preprocessor.py            # Data cleaning & normalisation
├── strategy/
│   ├── tire_model.py              # Tyre degradation modelling (linear + poly)
│   ├── pit_optimizer.py           # Pit stop strategy optimizer
│   └── scenario_simulator.py     # Counterfactual "what if" analysis
├── dashboard/
│   ├── app.py                     # Dash app initialisation
│   ├── layouts.py                 # 4-page layouts (Ferrari themed)
│   └── callbacks.py               # Interactive Plotly callbacks
├── utils/
│   └── helpers.py                 # Shared utility functions
└── tests/
    ├── test_config.py
    ├── test_preprocessor.py
    ├── test_tire_model.py
    ├── test_pit_optimizer.py
    └── test_helpers.py
```

---

## 🛠️ Installation

```bash
cd ferrari_intelligence
pip install -r requirements.txt
```

---

## 🚀 Usage

### Full Pipeline (Analysis + Dashboard)
```bash
python main.py
```

### Dashboard Only
```bash
python main.py --dash-only
```

### Custom Race Analysis
```bash
python main.py --year 2023 --race "Bahrain" --drivers LEC SAI
```

### Analysis Without Dashboard
```bash
python main.py --no-dash
```

### Debug Mode
```bash
python main.py --debug
```

The dashboard launches at **http://127.0.0.1:8050**

---

## 📊 Dashboard Pages

### Page 1 — Race Overview
- Season & Grand Prix selection dropdowns
- Position trace chart (lap-by-lap position changes)
- Lap time scatter plot (coloured by tyre compound)
- Stint summary table with average pace

### Page 2 — Telemetry Analysis
- Speed profile (km/h vs distance)
- Throttle & brake overlay chart
- DRS activation zones
- Driver delta comparison (Leclerc vs Sainz)

### Page 3 — Strategy Simulator
- Interactive parameter sliders (total laps, compound, pit loss)
- Optimal strategy recommendation
- All strategies ranked with time deltas
- Undercut / overcut analysis table

### Page 4 — Season Analysis
- 2023 Ferrari season KPIs (wins, podiums, DNFs)
- Race-by-race finishing positions
- Pit stop time comparison vs Red Bull
- Lost points analysis from strategy errors

---

## ⚙️ Strategy Engine

### Tyre Degradation Model
- Fits **linear** and **polynomial** regression curves per compound
- Automatic model selection via R² comparison
- Predicts lap time as f(tyre_age, fuel_load)

### Pit Stop Optimizer
- Evaluates all **1-stop, 2-stop, 3-stop** combinations
- Considers all compound permutations (S/M/H)
- Includes **undercut / overcut** simulation

### Counterfactual Simulator
- Detects **critical moments** (pit windows, position changes, tyre cliffs)
- Runs **"What if Ferrari had..."** analysis
- Outputs time delta and verdict (BETTER / NEUTRAL / WORSE)

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🎨 Ferrari Theme

| Element       | Colour   |
|---------------|----------|
| Primary Red   | `#DC0000` |
| Dark BG       | `#0D0D0D` |
| Card BG       | `#1E1E1E` |
| Accent Yellow | `#FFD700` |
| Leclerc       | `#DC0000` |
| Sainz         | `#FFD700` |

---

## 📦 Dependencies

| Library      | Purpose                           |
|-------------|-----------------------------------|
| FastF1      | F1 session & telemetry data       |
| Pandas      | Data manipulation                 |
| NumPy       | Numerical operations              |
| SciPy       | Interpolation for telemetry delta |
| scikit-learn| Tyre degradation regression       |
| Plotly       | Interactive visualisations        |
| Dash         | Web dashboard framework           |
| pytest       | Unit testing                      |

---

## 📋 Default Test Race

**2023 Bahrain Grand Prix** — Season opener featuring:
- Leclerc vs Sainz strategy comparison
- Multiple tyre compounds used
- Competitive pit stop strategies

---
## 👨‍💻 Author

**Batuhan Küçükaydın**  
Software Engineer | Computer Engineer | iOS Developer  
📫 [LinkedIn](https://linkedin.com/in/batuhankucukaydin) • [GitHub](https://github.com/batukucukaydin) • [Medium](https://medium.com/@batukucukaydin)

---

"Everybody's a Ferrari fan. Even if they say they're not, they are a Ferrari fan." 

