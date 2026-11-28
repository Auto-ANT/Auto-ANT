# Auto-ANT (multi-file): a modified version of Auto ANT

This is a modified version of **Auto ANT (Auto Analysis and Tables)**, the patch-clamp analysis tool by Pizzirusso, Sundström and Arroyo-García:
<https://github.com/Auto-ANT/Auto-ANT>.

It builds on the latest version of the original repository when these changes were made: commit `0aca82e`. In that version, the program code was last changed by the authors on 21 March 2025. This version adds three things:

- **Corrected calculations** for several values in the Neuronal overview and Passive membrane properties tables.
- **More robust analysis.** A measurement that can't be made leaves one cell blank instead of dropping the whole cell's row. The membrane time constant has a documented fallback order for noisy recordings.
- **A new option** that combines several recordings (.abf files) from the **same neuron** into one row of the Neuronal overview.

With the new option switched off, this version runs the same analysis as before, with the corrections below applied.

> **Please cite the original Auto ANT paper** when you use this software:
> Pizzirusso, G., Sundström, S. & Arroyo-García, L.E. Efficient, Automatic, and Reproducible Patch Clamp Data Analysis with "Auto ANT", a User-Friendly Interface for Batch Analysis of Patch Clamp Recordings. *Neuroinformatics* 23, 24 (2025). <https://doi.org/10.1007/s12021-025-09721-w>
>
> Also cite the packages it relies on (see [References](#references)).

---

## Contents
- [Summary of changes](#summary-of-changes)
- [New: combining several files from the same neuron](#new-combining-several-files-from-the-same-neuron)
- [Installation](#installation)
- [How to use](#how-to-use)
- [How the Neuronal overview values are calculated](#how-the-neuronal-overview-values-are-calculated)
- [Known limitations](#known-limitations)
- [Files changed](#files-changed)
- [References](#references)
- [License](#license)

---

## Summary of changes

| # | Area | Original behaviour | This version |
|---|---|---|---|
| 1 | **Sag amplitude and sag ratio** (Neuronal overview) | Measured on the **first sweep** of the file, whatever its current. Gave an empty sag amplitude, or a meaningless sag ratio, when the first sweep was not hyperpolarizing, for example in protocols that run from high to low currents. | Measured on the sweep with the **lowest (most negative) injected current**. The sag ratio is left blank when eFEL finds no sag amplitude. The log states which sweep was used. |
| 2 | **Input resistance** (Passive membrane properties, per sweep) | Absolute steady-state voltage ÷ current (V<sub>ss</sub> / I), with no baseline subtracted. | Voltage change from the baseline of the same sweep: **(V<sub>ss</sub> − V<sub>base</sub>) / I**. The **Capacitance** column (τ / R<sub>in</sub>) is corrected with it. |
| 3 | **Input resistance** (Neuronal overview) and the **Current-voltage plot** | Slope of the raw V<sub>ss</sub> against current. Included depolarizing steps up to +100 pA, and one code branch had no current limit. Through a single point the slope is meaningless. | Slope of the linear regression of **ΔV = V<sub>ss</sub> − V<sub>base</sub>** (same sweep) on current, using **only negative, spike-free steps**. With fewer than two different negative currents, **ΔV / I** is used and logged. The plot shows ΔV, and its title equals the overview value. |
| 4 | **Injected current** read from the protocol | Always averaged at a fixed **600–601 ms**, which misreads protocols whose step does not cover 600 ms. | Averaged over the **middle 80 % of the stimulation window** you enter ("Protocol starts/ends"). This applies to all tables and plots. |
| 5 | **Rheobase and AP1 values** (Neuronal overview) | The **first sweep in recording order** with action potentials. With descending protocols this is the strongest step, not the rheobase. | The spiking sweep (≥ 0 pA) with the **lowest current**. AP1 values come from its first spike. |
| 6 | **Failed measurements** (Neuronal overview) | Any failure dropped the whole cell from the table. For example, a cell that never fires raised `KeyError: 'Rheobase (pA)'`. | **Only that cell is left blank**, and the reason appears in the status window (⚠) and the log. Wrong channel settings, or protocol times outside the recording, still stop the file, because every value would be wrong. |
| 7 | **Membrane time constant** (Neuronal overview) | Mean eFEL τ of spike-free sweeps between −50 and −40 pA. Blank if there is no such sweep or the fit fails, for example on noisy recordings. | The same first choice, followed by a **fallback order**: a smaller negative step, then low-pass filtered traces (see [below](#membrane-time-constant)). The log states which of the 5 options was used. The Passive membrane properties table is **unchanged** (raw τ per sweep). |
| 8 | **Display in macOS Dark Mode** | Checkbox labels were invisible: white text on a white background. | Checkbox text is always black, and windows use the light appearance. |
| 9 | **Help texts (tooltips)** | Did not describe the calculations above. | Updated for input resistance, time constant and the new option. |
| 10 | **Several files per neuron** | Not available. | **New option**, described in the next section. |

Values not listed here are calculated exactly as in the original. This includes the Firing properties table, the passive per-sweep features other than input resistance and capacitance, AP shape features and the threshold. The one exception is item 4, the current readout, which every table uses.

---

## New: combining several files from the same neuron

Sometimes one neuron is recorded in several .abf files, for example a 25 pA-step protocol followed by a 50 pA-step protocol. With the new option, the **Neuronal overview** gets **one row per neuron**, combining all of its files:

| Value | How it is combined |
|---|---|
| **Cell name** / **Files** | The neuron name you give in the mapping. A new **Files** column lists the files that were combined. |
| Resting membrane potential | Baseline of the first sweep of the **first file** (alphabetical order). |
| Sag amplitude, Sag ratio | The sweep with the **lowest current across all files**. If several files reach the same lowest current, the first file is used. |
| Input resistance | **One regression** of ΔV on current, pooling the negative, spike-free sweeps of **all** files. ΔV is measured from each sweep's own baseline, so a drift in resting potential between recordings does not distort the slope. |
| Membrane time constant | The fallback order below, applied across **all** of the neuron's files. |
| Membrane capacitance | Time constant ÷ input resistance. |
| Rheobase and AP1 values | The **lowest current with action potentials** across all files. |

- **Tables that stay per file:** the Passive membrane properties table, the Firing properties table and the per-file plots.
- **Extra plot:** for neurons with more than one file, `<neuron>_combined_current_voltage_linear_regression.png` shows the ΔV points of every file (coloured by file) with the pooled regression line.
- **Single-file neurons:** a neuron with only one file gets the same values as with the option switched off.

---

## Installation

**Which option to use**

| Your computer | Option |
|---|---|
| Mac with Apple Silicon (M1, M2, M3, M4 …) | **A**: the ready-to-use app |
| Windows PC, Intel Mac, Linux | **B**: run from source |

There is **no ready-to-use Windows (PC) app** of this modified version yet.

> **Don't use the apps in the `Ready_to_use_applications/` folder.** `AutoANT-Mac.zip` and `AutoANT-PC.zip` there are the **original** Auto ANT apps made by its authors, copied over with the original repository. They do **not** include any of the changes described here. The modified app is only on this repository's **Releases** page.

### Option A: ready-to-use Mac app (Apple Silicon)
The app needs no Python or Terminal. It runs on **Apple Silicon Macs** (M1, M2, M3, M4 …), **not Intel Macs**, with macOS 11 or later and about 1.5 GB of free disk space.

**Download:** [Releases](../../releases/latest) → **`Auto-ANT-multifile-AppleSilicon.zip`** (about 326 MB, release `v1.0-multifile`).
- **What's in the zip:** the app, a short `How to install.txt` and the `Sample_dataset` for a quick test (recording channel 0, protocol channel 1, protocol 115–815 ms).
- **Which code it contains:** exactly the code in this repository (app build `20261004-232131`).

1. Download the zip and unzip it.
2. Drag **`Auto-ANT (multi-file).app`** into the **Applications** folder.
3. Open it the first time:
   - The app is not from an identified developer, so macOS blocks a plain double-click.
   - **Right-click** the app, choose **Open**, then click **Open** again.
   - On newer macOS without an "Open" button: double-click once, then go to **System Settings → Privacy & Security** and click **Open Anyway**.
4. The first launch unpacks the app (about 15–60 s). Later launches are quick.
   - The unpacked program lives in `~/Library/Application Support/Auto-ANT (multi-file)`.
   - A troubleshooting log is in `~/Library/Logs/Auto-ANT (multi-file).log`.

The app contains this code and a complete Python environment packed with *conda-pack*. To uninstall, delete the app and the two locations above.

### Option B: run from source (Windows, Intel Mac, Linux, or any computer)
This needs [conda](https://docs.conda.io/) and Python **3.9**. The original project uses 3.9.1; this version was tested with 3.9.25, because 3.9.1 is not available for Apple Silicon.

```bash
conda create -n autoant python=3.9
```
```bash
conda activate autoant
```
```bash
pip install -r requirements.txt
```

**On Apple Silicon Macs**, two pinned packages have no ready-made build for pip: `tables` (PyTables) and `psycopg2-binary`. Install them first, then install the rest:
```bash
conda install pytables=3.9.2
```
```bash
pip install --only-binary :all: psycopg2-binary
```
```bash
grep -v -e '^tables==' -e '^psycopg2-binary==' requirements.txt > requirements_rest.txt
```
```bash
pip install -r requirements_rest.txt
```

The new code also uses **SciPy** (`scipy.signal`). SciPy is installed automatically as a dependency of IPFX; version 1.10.1 was tested.

Start the program from the repository folder, because Auto ANT finds its settings files relative to it:
```bash
python run_analysis.py
```

---

## How to use

1. **Input folder:** select the folder with your .abf files.
2. **Output folder name:** results are saved in `<input folder>/Auto ANT output/<output folder name>`. Always enter a name, so earlier results are not overwritten.
3. **Recording channel / Protocol channel:** the channels of the membrane voltage and of the current command.
4. **Protocol starts / ends (ms):** the **actual** start and end of the current step. The injected current is now read inside this window, and τ, sag and steady-state values depend on it, so enter the real step times.
5. Choose the tables and plots, then click **Run Analysis**.

The window title is **"Auto ANT (multi-file)"**.

### Combining files from the same neuron
1. Select the input folder.
2. Click **Map files to neurons…**. A window lists every .abf file. Give files recorded from the same neuron the **same name** in the *Neuron* column, then click **Save**.
   - The mapping is saved as **`neuron_mapping.csv`** (columns `file`, `neuron`) in the input folder. It is remembered next time, and you can also edit it in Excel.
   - Files missing from the mapping are analysed as their own neuron, and this is noted in the log.
3. Saving ticks **"Several files belong to the same neuron"** automatically. Running with the box ticked but without a saved mapping shows *"Map files to neurons first"*.
4. Click **Run Analysis**. After the per-file results, the status window lists **"Neuronal overview per neuron"**, with one ✔ line per neuron.

### Status window symbols
| Symbol | Meaning |
|---|---|
| ✔ | The file or neuron was added successfully. |
| ✖ | A table or plot could not be created for that file. The short reason follows; the full error is in **Detailed Logs**. |
| ⚠ | A value was **left blank** in the Neuronal overview. The reason is given, for example *"Rheobase and AP1 values left blank (no sweep with action potentials)"*. |
| ⓘ | A value was calculated with a **fallback** option, for example the membrane time constant from a smaller step or a filtered trace. |

---

## How the Neuronal overview values are calculated

The features below come from **eFEL** unless stated otherwise. In this table, V<sub>base</sub> is eFEL `voltage_base`, the mean voltage over the last 10 % of the time before stimulus onset. V<sub>ss</sub> is eFEL `steady_state_voltage_stimend`, the mean over the last 10 % of the stimulus. I is the injected current: the mean of the command waveform over the middle 80 % of the stimulation window.

| Value | Calculation |
|---|---|
| Resting membrane potential | V<sub>base</sub> of the first sweep. |
| Sag amplitude | eFEL `sag_amplitude` (V<sub>ss</sub> − minimum voltage during the stimulus) on the lowest-current sweep. |
| Sag ratio | eFEL `sag_ratio2` = (V<sub>base</sub> − V<sub>ss</sub>) / (V<sub>base</sub> − minimum voltage), on the same sweep. 1 means no sag. |
| Input resistance | Slope of the least-squares line of ΔV = V<sub>ss</sub> − V<sub>base</sub> against I, over negative, spike-free steps (`numpy.polyfit`, degree 1). With fewer than two different negative currents: the mean of ΔV / I. mV / pA = GΩ. |
| Membrane time constant | eFEL `time_constant` with the fallback order below. |
| Membrane capacitance | τ / input resistance (ms / GΩ = pF). |
| Rheobase | The lowest current ≥ 0 pA in a sweep with action potentials. A sweep counts as spiking when eFEL detects spikes and IPFX reports a firing rate above 0. |
| AP1 values | First spike of the rheobase sweep: eFEL `AP_amplitude`, `peak_voltage`, `AP_width`, `spike_half_width`, `AP_begin_voltage` (threshold), `AP_peak_upstroke`/`downstroke`, rise/fall rate and time, `AHP_depth_abs`, `AHP_time_from_peak`, `time_to_first_spike`. |

### Membrane time constant
The overview uses the **first option that gives a value**:

1. **Raw** trace, spike-free sweeps between **−50 and −40 pA** (the original rule); the mean of the fits that succeed.
2. **Raw** trace, the **next smaller negative step**: the current closest to −40 pA with −40 < I < 0, for example −25 pA.
3. **Low-pass filtered** trace, the −50 to −40 pA sweeps.
4. **Low-pass filtered** trace, the smaller step.
5. **Left blank**, with the reason in the log.

**The filter.** A 4th-order **Butterworth** low-pass filter at **1 kHz**, applied forwards and backwards (`scipy.signal.butter` + `scipy.signal.filtfilt`), so there is no time shift. On clean recordings that can also be fitted raw, it changed τ by at most about 1.5 %. It is only used when the raw fit fails, typically because the trace is too noisy for eFEL to find the voltage decay ("Trace fall time too short").

**In the log.** The log names the option and the sweeps used, for example:
`Membrane time constant: option 3 of 5 - 1 kHz low-pass filtered, -50 to -40 pA: sweep 3 (-50 pA) (not used: raw -50 to -40 pA could not be fitted; no smaller negative step (-40 to 0 pA))`

**Not used for the per-sweep table.** The **Passive membrane properties** table keeps the raw eFEL τ for each sweep, blank where the fit fails.

---

## Known limitations
- **The two input-resistance values differ on purpose.** Overview capacitance uses the **regression slope** of ΔV; the passive table uses **ΔV / I of each sweep**.
  - They agree for cells with a linear current-voltage relationship.
  - They can differ in cells with inward rectification or a strong sag, where ΔV / I falls with larger hyperpolarizing steps.
- **Rheobase is limited by the step size.** It is the lowest tested current that fires. With 50 pA steps, the true rheobase can lie anywhere above the previous step.
- **The action potential threshold uses eFEL defaults** (`AP_begin_voltage`). It is the first point where dV/dt ≥ 10 mV/ms for more than 3 samples, after resampling to 0.1 ms. In very noisy recordings it is known less precisely.
- **τ depends on the stimulus start you enter**, because the fit starts there. Enter the true step onset.
- **The ready-made app is Apple Silicon only.** Use Option B on other computers.
- **The sag-ratio tooltip formula is still the original wording.** The calculation is the one given in the table above.

---

## Files changed
Compared with the original repository (`main/` folder):

| File | Change |
|---|---|
| `main/analysis/create_tables.py` | Sag sweep selection; input resistance (ΔV regression and per-sweep ΔV/I); rheobase rule; blank-cell handling; τ fallback order; combined-neuron overview. |
| `main/analysis/create_plots.py` | The current-voltage plot uses ΔV; new combined-neuron plot. |
| `main/analysis/run_model.py` | Current read inside the stimulation window; status-window notes; combined-neuron overview step. |
| `main/utils.py` | New `input_resistance_regression` helper. |
| `main/GUI.py` | "Several files belong to the same neuron" checkbox, **Map files to neurons…** button, window title. |
| `main/neuron_mapping.py` | **New**: mapping window and `neuron_mapping.csv`. |
| `main/gui_style_definitions.py` | Dark Mode fix for checkbox labels. |
| `main/neuronal_overview_config.py` | Updated tooltips (input resistance, time constant). |
| `main/passive_membrane_properties_config.py` | Updated tooltip (input resistance). |

All other files are unchanged from the original.

---

## References

**Auto ANT (original software)**
- Pizzirusso, G., Sundström, S. & Arroyo-García, L.E. (2025). Efficient, Automatic, and Reproducible Patch Clamp Data Analysis with "Auto ANT", a User-Friendly Interface for Batch Analysis of Patch Clamp Recordings. *Neuroinformatics* 23, 24. <https://doi.org/10.1007/s12021-025-09721-w>
- Source code: <https://github.com/Auto-ANT/Auto-ANT>

**Libraries used by the analysis and by these modifications.** Versions are those pinned in `requirements.txt`, or tested.

| Library | Used for | Reference |
|---|---|---|
| **eFEL** 5.5.0 | All electrophysiological features: `voltage_base`, `steady_state_voltage_stimend`, `sag_amplitude`, `sag_ratio2`, `time_constant`, spike and AP features, threshold (`AP_begin_voltage`). | Ranjan, R., Van Geit, W., Moor, R., Rössert, C., Riquelme, J. L., Damart, T., Jaquier, A., Tuncel, A., Mandge, D., & Kilic, I. (2024). eFEL (5.7.13). Zenodo. <https://doi.org/10.5281/zenodo.14222078>. This is the reference given by Auto ANT; the analysis itself uses eFEL 5.5.0. <https://github.com/BlueBrain/eFEL> |
| **IPFX** 2.0.0 | Confirming that a sweep contains action potentials (rheobase sweep selection), as in the original. | Allen Institute for Brain Science. IPFX: Intrinsic Physiology Feature eXtractor. <https://github.com/AllenInstitute/ipfx> |
| **NumPy** 1.23.5 | Input-resistance regression (`numpy.polyfit`), averages. | Harris, C.R., Millman, K.J., van der Walt, S.J. *et al.* (2020). Array programming with NumPy. *Nature* 585, 357–362. <https://doi.org/10.1038/s41586-020-2649-2> |
| **SciPy** 1.10.1 | Butterworth low-pass filter for the τ fallback (`scipy.signal.butter`, `scipy.signal.filtfilt`). | Virtanen, P., Gommers, R., Oliphant, T.E. *et al.* (2020). SciPy 1.0: fundamental algorithms for scientific computing in Python. *Nature Methods* 17, 261–272. <https://doi.org/10.1038/s41592-019-0686-2> |
| **pandas** 1.5.3 | Tables, Excel export, reading/writing `neuron_mapping.csv`. | McKinney, W. (2010). Data Structures for Statistical Computing in Python. *Proc. 9th Python in Science Conference*, 56–61. <https://doi.org/10.25080/Majora-92bf1922-00a>; The pandas development team. pandas-dev/pandas: Pandas. Zenodo. <https://doi.org/10.5281/zenodo.3509134> |
| **Matplotlib** 3.9.4 | Current-voltage plots, including the combined-neuron plot. | Hunter, J.D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering* 9(3), 90–95. <https://doi.org/10.1109/MCSE.2007.55> |
| **pyABF** 2.3.8 | Reading Axon Binary Format (.abf) files. | Harden, S.W. pyABF: a Python library for reading electrophysiology data from Axon Binary Format (ABF) files. <https://github.com/swharden/pyABF> |
| **openpyxl** 3.1.5 | Writing the Excel files (via pandas). | <https://openpyxl.readthedocs.io> |
| **Tkinter** (Python standard library) | Graphical interface, including the mapping window. | <https://docs.python.org/3/library/tkinter.html> |
| **conda-pack** | Packing the Python environment into the ready-to-use Mac app. | <https://conda.github.io/conda-pack/> |

**Methods**
- Butterworth filter: Butterworth, S. (1930). On the theory of filter amplifiers. *Experimental Wireless and the Wireless Engineer* 7, 536–541.

No source code from other projects was copied into these modifications. The new code calls the libraries above through their public functions.

---

## License
The original Auto ANT repository does not include a license file. This modified version is shared to document and make available the corrections and the multi-file option. All rights to the original Auto ANT code remain with its authors.

If you are one of the original authors and would like these changes merged, changed or removed, please open an Issue.

*Modified by: Anna Canella, 2026.*
