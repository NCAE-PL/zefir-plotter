# Zefir utils

Project developed and maintained by **NCAE**.

---

## 📖 Description

**Zefir utils** is a Python library for generating analytical visualizations and Excel datasets from optimization model results produced with **PyZefir**.

The library automates the preparation of PNG plots and corresponding Excel files. Each Excel file contains the data used to create its matching plot, making it possible to inspect and reuse the underlying results.

Main features:
- Generation of analytical plots in PNG format.
- Automatic generation of an Excel file containing the data used by each plot.
- Support for multiple plot categories, including generation, installed capacity, costs, emissions, demand, hourly profiles, and LCOE analyses.
- JSON-based configuration of plot appearance, units, scaling, filtering, aggregation, and plot-specific behavior.
- Integration with results produced by PyZefir.

---

## 🚀 Installation

### Standard

    pip install .

For consistent results, it is recommended to install **pyzefir** and **zefir-analytics** in versions compatible with the versions used to produce the model results.

---

## ⚙️ Usage

Run the plot generator with the model configuration file and the plot configuration file:

    generate_plots config.ini graph_config.json

The generator creates PNG plots and corresponding Excel files. Each Excel file has the same base name as its plot and contains the data used to generate that plot.

See `docs/USAGE.md` for details about input files, configuration options, plot categories, and output structure.

---

## 📚 Documentation

Project documentation is available here:

- 📖 Usage and configuration: `docs/USAGE.md`

The usage guide describes:
- Input files and report generation.
- General plot configuration.
- Available plot categories and their options.
- Units, scaling, aggregation, filtering, and output settings.
- PNG and Excel outputs.

---

## 🤝 Contributing

See contribution guidelines:

- 👉 `CONTRIBUTING.md`

---

## 🔒 License

This project is licensed under the **MIT License**.

Copyright (c) NCAE.

---

## 🏢 Ownership

This repository and its contents are owned and maintained by **NCAE**.

---

## 📬 Contact

For questions or support, contact the maintainers or open an issue.
