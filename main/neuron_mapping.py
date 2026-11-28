"""
neuron_mapping.py

This file contains the logic for neurons recorded across several files.
The mapping window lets the user give each .abf file in the input folder a neuron name. Files with the same
neuron name are combined into one row of the neuronal overview table. The mapping is saved as
neuron_mapping.csv in the input folder, so it is remembered (it can also be edited in Excel).
"""
import os
import logging
from tkinter import ttk, Frame, Toplevel, Canvas, Scrollbar, VERTICAL
import pandas as pd
from gui_style_definitions import init_gui_style

mapping_file_name = 'neuron_mapping.csv'


def get_mapping_path(input_folder):
    return os.path.join(input_folder, mapping_file_name)


def mapping_exists(input_folder) -> bool:
    return os.path.exists(get_mapping_path(input_folder))


def list_abf_files(input_folder):
    return sorted(x for x in os.listdir(input_folder) if x.endswith('.abf'))


def read_mapping(input_folder) -> dict:
    """{file: neuron} from neuron_mapping.csv, or empty if there is no mapping yet"""
    if not mapping_exists(input_folder):
        return {}
    mapping = pd.read_csv(get_mapping_path(input_folder), dtype = str).fillna('')
    return {row['file'].strip(): row['neuron'].strip() for _, row in mapping.iterrows() if row['file'].strip()}


def load_neuron_mapping(input_folder, files) -> dict:
    """
    Group files by neuron: {neuron: [files]}. Files are in alphabetical order within each neuron, and
    neurons in the order of their first file. Files missing from the mapping (or without a neuron name)
    are analysed as their own neuron.
    """
    mapping = read_mapping(input_folder)
    neurons = {}
    for file in sorted(files):
        neuron = mapping.get(file, '')
        if not neuron:
            neuron = file[:-4]
            logging.warning(f"{file} is not in {mapping_file_name} - it is analysed as its own neuron")
        neurons.setdefault(neuron, []).append(file)
    return neurons


#! ------------------------------ Mapping window ------------------------------
def open_mapping_window(input_folder, on_save = None):
    """
    Window listing every .abf file in the input folder with an editable neuron name.
    on_save(number_of_files, number_of_neurons) is called after the mapping has been saved.
    """
    files = list_abf_files(input_folder)
    try:
        mapping = read_mapping(input_folder)
    except Exception as e:
        logging.error(f"Could not read {mapping_file_name}: {e}")
        mapping = {}

    top = Toplevel()
    init_gui_style(top)
    top.title("Map files to neurons")
    top.grid_columnconfigure(0, weight = 1)
    top.grid_rowconfigure(2, weight = 1)

    title = ttk.Label(top, text = "Map files to neurons", style = "TopHeader.TLabel")
    title.grid(row = 0, column = 0, sticky = 'w', pady = (5,3), padx = (10, 10))

    description_text = "\
Give files recorded from the same neuron the same neuron name. They are combined into one row of the\n\
neuronal overview table; files with different names stay separate neurons. The passive membrane properties\n\
and firing properties tables are not affected. The mapping is saved as neuron_mapping.csv in the input folder.\n"
    description = ttk.Label(top, text = description_text, style = "pText.TLabel")
    description.grid(row = 1, column = 0, sticky = 'w', padx = (10, 10), columnspan = 2)

    # Scrollable list of files
    canvas = Canvas(top, background = 'white', highlightthickness = 0, height = min(500, 30*len(files) + 40))
    scrollbar = Scrollbar(top, orient = VERTICAL, command = canvas.yview)
    canvas.configure(yscrollcommand = scrollbar.set)
    canvas.grid(row = 2, column = 0, sticky = 'nsew', padx = (10, 0))
    scrollbar.grid(row = 2, column = 1, sticky = 'ns')

    frame = Frame(canvas, background = 'white')
    canvas.create_window((0, 0), window = frame, anchor = 'nw')
    frame.bind('<Configure>', lambda event: canvas.configure(scrollregion = canvas.bbox('all')))
    canvas.bind_all('<MouseWheel>', lambda event: canvas.yview_scroll(-1*event.delta, 'units') if canvas.winfo_exists() else None)

    file_header = ttk.Label(frame, text = "File", style = "MidHeader.TLabel")
    file_header.grid(row = 0, column = 0, sticky = 'w', padx = (0, 30))
    neuron_header = ttk.Label(frame, text = "Neuron", style = "MidHeader.TLabel")
    neuron_header.grid(row = 0, column = 1, sticky = 'w')

    entries = {}
    for row, file in enumerate(files, start = 1):
        file_label = ttk.Label(frame, text = file[:-4], style = "Variable.TLabel")
        file_label.grid(row = row, column = 0, sticky = 'w', padx = (0, 30), pady = 2)
        entry = ttk.Entry(frame, style = 'Default.TEntry', width = 30)
        entry.insert(0, mapping.get(file) or file[:-4])
        entry.grid(row = row, column = 1, sticky = 'w', pady = 2)
        entries[file] = entry

    error_label = ttk.Label(top, text = "", style = "Error.TLabel")

    def save_mapping():
        rows = [{'file': file, 'neuron': entry.get().strip() or file[:-4]} for file, entry in entries.items()]
        try:
            pd.DataFrame(rows).to_csv(get_mapping_path(input_folder), index = False)
        except Exception as e:
            logging.error(f"Could not save {mapping_file_name}: {e}")
            error_label.config(text = f"Could not save the mapping: {e}")
            error_label.grid(row = 4, column = 0, sticky = 'w', padx = (10, 10))
            return

        number_of_neurons = len({row['neuron'] for row in rows})
        logging.info(f"Saved {mapping_file_name}: {len(rows)} files, {number_of_neurons} neurons")
        if on_save:
            on_save(len(rows), number_of_neurons)
        top.destroy()

    save_button = ttk.Button(top, text = "Save", command = save_mapping, style = 'Save_settings.TButton')
    save_button.grid(row = 3, column = 0, padx = (10, 0), pady = (20, 20), sticky = 'w')
