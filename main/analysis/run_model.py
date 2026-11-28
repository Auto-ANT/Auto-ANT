"""
run_analysis.py 
This file is called for each .abf file, and based on the users selections it evaluates which tables and charts to create.
It then calls other functions in other files to create said tables and charts, and saves them.

Input: Class of information from the GUI,
Output: Status on success or fail for all files.
"""
import os
import pyabf
import pandas as pd
import openpyxl
from tkinter import END
import logging

import matplotlib.pyplot as plt


from main.analysis.create_plots import create_plot_firing_current, \
                                create_plot_recording, \
                                create_plot_protocol, \
                                create_plot_current_voltage, \
                                create_plot_grouped_current_voltage

from main.analysis.create_tables import create_ap_table,\
                                    create_membrane_table,\
                                    create_neuronal_overview_table,\
                                    collect_recording_sweeps,\
                                    create_grouped_neuronal_overview_table,\
                                    ap1_columns

from utils import get_resource_path, simplify_error_message
from neuron_mapping import load_neuron_mapping


#! Saving
def create_and_add_sheet_to_excel(file_name, iterator_number, cell_file_name, table, cols_to_export:False): 
    # Name the sheet 
    sheetname = f'cell {cell_file_name[:-4]}'

    # Convert the file name to an excel file
    full_file_name = get_resource_path(file_name + '.xlsx')

    # If the user has subset columns
    if cols_to_export:
        table = table[cols_to_export]

    # If its the first cell, create the file
    if iterator_number == 0:
        # table.to_excel(full_file_name, sheet_name= sheetname, index=False) 
        with pd.ExcelWriter(full_file_name, mode = 'w', engine='openpyxl') as writer:
                table.to_excel(writer, sheet_name = sheetname, index=False) 

    # If the file already exists, add a new sheet to it
    else:
        if os.path.exists(full_file_name):
            # Maybe check if the file exists first? If so 
            with pd.ExcelWriter(full_file_name, mode = 'a', if_sheet_exists="replace", engine='openpyxl') as writer:
                table.to_excel(writer, sheet_name = sheetname, index=False) 

        else:
            # Maybe check if the file exists first?
            with pd.ExcelWriter(full_file_name, mode = 'w', engine='openpyxl') as writer:
                table.to_excel(writer, sheet_name = sheetname, index=False)             


def create_and_add_row_to_excel(file_name, iterator_number, cell_name,  table, cols_to_export:False, source_files = None): 
    
    # Name the sheet 
    sheetname = 'Cell Overview'
    full_file_name = get_resource_path(file_name + '.xlsx')

    # The first column should be the cell name
    if source_files is None:
        table.insert(0, 'Cell name', [cell_name[:-4]])
    else:
        # Neuron combined from several files - keep the neuron name and list its files next to it
        table.insert(0, 'Cell name', [cell_name])
        table.insert(1, 'Files', [', '.join(file[:-4] for file in source_files)])
        if cols_to_export:
            cols_to_export = ['Cell name', 'Files'] + [col for col in cols_to_export if col != 'Cell name']

    # If the user has subset columns
    if cols_to_export:
        table = table[cols_to_export]

    # If its the first cell, create the file
    if iterator_number == 0:
        with pd.ExcelWriter(full_file_name, mode = 'w', engine='openpyxl') as writer:
            table.to_excel(writer, sheet_name = sheetname, index=False) 
          
    # If the file already exists, add a new sheet to it
    else:
        # Load the existing workbook
        if os.path.exists(full_file_name):
            current_table = pd.read_excel(full_file_name, sheet_name=sheetname, engine='openpyxl')
            # Append the new data to the current table
            updated_table = pd.concat([current_table, table], ignore_index=True)
        else:
            # If the file somehow doesn't exist, initialize it with the current table
            updated_table = table
       
        # Save the updated data to the Excel file
        with pd.ExcelWriter(full_file_name, mode='w',  engine='openpyxl') as writer:
            updated_table.to_excel(writer, sheet_name=sheetname, index=False)


def get_cols_to_export(file_name):
    # Final step - convert selected fields to list of columns. maybe do this in other code. 
    try:
        cols_to_export_path = get_resource_path(file_name)
        cols_to_export = pd.read_csv(cols_to_export_path)           
        # cols_to_export = pd.read_csv(file_name)
        cols_to_export = cols_to_export[cols_to_export["to_include"] == 1]["column"].tolist()
        
    except Exception as e:
        cols_to_export = False 
    
    return cols_to_export



def update_gui_status_table(status_list, file, gui_status_table, root) -> bool:
    """ 
    Now, we check the status output from all files.
    If all created files were successful - Report total succeess and print it in the tree, return all_successful = True
    If any one failed, show all fails statuses and return all_successful = False
    """
    
    def update_error_status_individual_files(target_file, gui_status_table, e, root):
        """Update status in the status treeview for individual files"""
        if e:
            cross_mark = "\u2716"  # ✖
            warning_sign = "\u26A0"  
            output_text = f"{cross_mark} {target_file} failed because:"
            
            # Status of file
            display_status_message(output_text, gui_status_table,root)
            # Convert the error message (which is in the log) to a simpler error message
            simplified_error_message = simplify_error_message(e, target_file)
            display_status_message(f"{warning_sign} {simplified_error_message}", gui_status_table,root)

        else:
            tick_mark = "\u2714"  # ✔
            output_text = f"{tick_mark} {target_file}"
            
            # Status update
            display_status_message(output_text, gui_status_table,root)

    if not all(x.get("file_was_created") for x in status_list):
        # Some files failed
        all_successful = False

        # Status update
        output_text = f"{file[1][:-4]} - Contained errors"
        display_status_message(output_text,gui_status_table, root)

        # Display status for each individual file that was attempted to be created
        for file in status_list:
            update_error_status_individual_files(file['file'], gui_status_table, file['error_text'], root)
        
        # Add an empty row in the end if theres an error to make it easier to read
        display_status_message("",gui_status_table, root)
    else:
        # No errors - all files were successful
        all_successful = True
        
        tick_mark = "\u2714"  # ✔
        output_text = f"{tick_mark} {file[1][:-4]} -- Success"
        display_status_message(output_text,gui_status_table, root)

    return all_successful

def note_symbol(note: str) -> str:
    """Warning sign for values left blank, information sign for values calculated another way"""
    return "\u26A0" if "left blank" in note else "\u24D8"

def display_status_message(status_update: str, gui_status_table, root):
    """Add elements to the treeview"""
    gui_status_table.insert("",END, text = status_update)
    gui_status_table.see(gui_status_table.get_children()[-1]) 


#! MAIN
def run_analysis(data, file, gui_status_table, root):
    
    # ------------------------ Inputs ------------------------
    # Set channels
    channel = int(data.channel_1) #for recording
    channel_c = int(data.channel_2) #for current

    # Start and end of stimulation (ms)
    # When does your current injection start and end
    stim_start = float(data.start_stimulation)
    stim_end = float(data.end_stimulation)

    # Current steps - read the injected current inside the stimulation window (middle 80%, avoids the step edges)
    t1_c = stim_start + 0.1*(stim_end - stim_start)
    t2_c = stim_end - 0.1*(stim_end - stim_start)
        
    # ------------------------ For Output ------------------------
    # Establishes location for new folder  (same name as the excel file name)
    output_file_name_AP = str(data.ap_table_file_name)
    output_file_name_MB = str(data.membrane_table_file_name)
    output_file_name_NO = str(data.neuronal_overview_file_name)

    # Prepare Output
    folder_path = f'{data.input_folder_name}/Auto ANT output/{data.output_folder_name}' 
    final_output_file_name_AP = folder_path + '/' + output_file_name_AP
    final_output_file_name_MB = folder_path + '/' + output_file_name_MB
    final_output_file_name_NO = folder_path + '/' + output_file_name_NO

    # Checks if the folder exists, otherwise creates it
    if not os.path.exists(folder_path): 
        os.makedirs(folder_path)

    # ------------------------ Status Trackers ------------------------
    # All_succesful tracks the total status - i.e. if all files were successful - it returns true.
    # If any one file, for any abf file failed, Returns false
    all_files_were_successful = True
    # Status list logs each file that was created, the status (success or fail) and any error text if it failed 
    status_list = []
    # Neuronal overview values left blank or calculated another way
    overview_notes = []

    # ------------------------ Analysis and File Creation ------------------------
    # Only attempt analysis of a file if it is an abf file (just incase there's some other file there)
    if file[1].endswith('.abf'):
       
        # Define the full file path
        data_path = data.input_folder_name + '/' + file[1]
        
        # Ingest data 
        abf = pyabf.ABF(data_path)
        abf_c = pyabf.ABF(data_path)
        
        logging.info(f"Analyzing {file[1]}")

        # In file names, the [:-4] is included to remove '.abf' from the filename
        # Manipulate Data, Generate and Save Plots
        if data.graph_1_state:
            try:
                logging.info(f"Adding to Firing-Current Plot")
                firing_currents = create_plot_firing_current(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
                firing_currents.savefig(folder_path + f"/{file[1][:-4]}_firing_current.png", dpi=300)
                plt.close()

                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Firing-Current Plot")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Firing-Current Plot")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
          
            finally:
                plt.close()

            status_list.append({"file": "Firing Currents plot", "file_was_created": file_was_created, "error_text":error_text})

        if data.graph_2_state:
            try:
                logging.info(f"Adding to Recording Plot")
                input_resistance = create_plot_recording(abf,abf_c, channel, channel_c)
                input_resistance.savefig(folder_path + f"/{file[1][:-4]}_recording.png", dpi=300)
                plt.close()

                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Recording Plot")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Recording Plot")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
            
            finally:
                plt.close()

            status_list.append({"file": "Recording plot", "file_was_created": file_was_created, "error_text":error_text})

        if data.graph_3_state:
            try:
                logging.info(f"Adding to Protocol Plot")
                input_resistance_currents = create_plot_protocol(abf, abf_c, channel, channel_c)
                input_resistance_currents.savefig(folder_path + f"/{file[1][:-4]}_protocol.png", dpi=300)
                plt.close()
                
                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Protocol Plot")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Protocol Plot")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
            
            finally:
                plt.close()

            status_list.append({"file": "Protocol plot", "file_was_created": file_was_created, "error_text":error_text})

        if data.graph_4_state:
            try:
                logging.info(f"Adding to Current-voltage linear regression plot")
                current_voltage = create_plot_current_voltage(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
                current_voltage.savefig(folder_path + f"/{file[1][:-4]}_current_voltage_linear_regression.png", dpi=300)
                plt.close()

                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Current-voltage linear regression plot")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Current-voltage linear regression plot")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
            
            finally:
                plt.close()

            status_list.append({"file": "Current voltage linear regression plot", "file_was_created": file_was_created, "error_text": error_text})

        # ---------------------- Generate tables ----------------------
        if data.ap_table:
            try:
                logging.info(f"Adding to Firing Properties table")
                # Generate table with all columns
                complete_ap_table = create_ap_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
                # Convert selected fields from config to list of columns. 
                cols_to_export = get_cols_to_export('main/analysis/output_config/firing_properties_config.csv')
                # Export table data into new excel sheet
                create_and_add_sheet_to_excel(final_output_file_name_AP, file[0], file[1], complete_ap_table, cols_to_export)
                
                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Firing Properties table")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Firing Properties table")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")

            status_list.append({"file": output_file_name_AP, "file_was_created": file_was_created, "error_text":error_text})

        if data.membrane_table:
            try:
                logging.info(f"Adding to Passive Membrane Properties table")
                # Generate table
                complete_table_membrane_properties = create_membrane_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
                # Convert selected fields from config to list of columns. 
                cols_to_export = get_cols_to_export('main/analysis/output_config/passive_membrane_properties_config.csv')
                # Export table data into new excel sheet
                create_and_add_sheet_to_excel(final_output_file_name_MB, file[0], file[1], complete_table_membrane_properties, cols_to_export)
                # Load the workbook and immediately - this prevents a buggy behaviour
                workbook = openpyxl.load_workbook(f"{final_output_file_name_MB}.xlsx")
                workbook.close() 
                
                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Passive Membrane Properties table")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Passive Membrane Properties table")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")

            status_list.append({"file": output_file_name_MB, "file_was_created": file_was_created, "error_text":error_text})

        # When several files belong to the same neuron, the overview is built per neuron after all files (run_grouped_overview)
        if data.neuronal_overview_table and not data.multiple_files_per_neuron:
            try:
                logging.info(f"Adding to Neuronal Overview table")

                firing_properties_columns = ['Rheobase (pA)', 'AP1 Latency (ms)', 'AP1 amplitude (mV)', 
                                             'AP1 peak (mV)', 'AP1 width (ms)', 'AP1 half width (ms)', 
                                             'AP1 threshold (mV)', 'AP1 peak upstroke (V/s)', 
                                             'AP1 peak downstroke (V/s)', 'AP1 rise rate', 
                                             'AP1 fall rate', 'AP1 rise time (ms)', 'AP1 fall time (ms)', 
                                             'AHP1 abs depth', 'AHP1 time from peak (ms)', 
                                             'AHP1 depth from threshold (mV)']

                # Maybe implment so that it can subset mmbrane columns only 
                membrane_columns = ['Resting membrane potential (mV)', 'Sag amplitude (mV)', 'Sag ratio', 
                                    'Membrane Input Restance (GOhm)', 'Membrane time constant (ms)', 
                                    'Membrane capacitance (pF)']
                
                # Convert selected fields from config to list of columns. 
                cols_to_export = get_cols_to_export('main/analysis/output_config/neuronal_overview_config.csv')
                
                # Check if firing properties columns are included.
                # If they are - test for spikes, Else Dont test for spikes no test for spikes
                include_fp = bool(set(cols_to_export) & set(firing_properties_columns))
                # Generate table with all columns
                complete_neuronal_overview_table, overview_notes = create_neuronal_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp)

                # Export table data into excel
                create_and_add_row_to_excel(final_output_file_name_NO, file[0], file[1],complete_neuronal_overview_table, cols_to_export)

                file_was_created = True
                error_text = False
                logging.info(f"--> Added successfully to Neuronal Overview table")

            except Exception as e:
                file_was_created = False
                error_text = e
                logging.error(f"--> Errors when added to Neuronal Overview table")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")

            status_list.append({"file": output_file_name_NO, "file_was_created": file_was_created, "error_text":error_text})

        # Verify the outcome of each file.
        # If any file failed, list all fails with their respective status
        all_files_were_successful = update_gui_status_table(status_list, file, gui_status_table, root)

        # Neuronal overview values left blank or calculated another way (also in the log)
        for note in overview_notes:
            display_status_message(f"{note_symbol(note)} {file[1][:-4]}: {note}", gui_status_table, root)
  
    return all_files_were_successful
    


#! Neuronal overview for neurons recorded across several files
def describe_error(e, target_file):
    """Short error text for the status window"""
    try:
        simplified_error_message = simplify_error_message(e, target_file)
    except Exception:
        simplified_error_message = None
    return simplified_error_message or f"{type(e).__name__}: {e}"


def run_grouped_overview(data, gui_status_table, root) -> bool:
    """
    Neuronal overview table when several files belong to the same neuron (neuron_mapping.csv in the input folder):
    one row per neuron, built from all of its files (see create_grouped_neuronal_overview_table).
    Called once, after all files have been analysed. A file that cannot be analysed is left out of its neuron.
    Returns True if every file and neuron was added successfully.
    """
    cross_mark = "\u2716"  # ✖
    tick_mark = "\u2714"  # ✔
    warning_sign = "\u26A0"

    # ------------------------ Inputs ------------------------
    channel = int(data.channel_1) #for recording
    channel_c = int(data.channel_2) #for current
    stim_start = float(data.start_stimulation)
    stim_end = float(data.end_stimulation)
    # Current steps - read the injected current inside the stimulation window (middle 80%, avoids the step edges)
    t1_c = stim_start + 0.1*(stim_end - stim_start)
    t2_c = stim_end - 0.1*(stim_end - stim_start)

    # ------------------------ For Output ------------------------
    output_file_name_NO = str(data.neuronal_overview_file_name)
    folder_path = f'{data.input_folder_name}/Auto ANT output/{data.output_folder_name}' 
    final_output_file_name_NO = folder_path + '/' + output_file_name_NO
    if not os.path.exists(folder_path): 
        os.makedirs(folder_path)

    logging.info("++++++++++ Neuronal overview per neuron (combined files) ++++++++++")
    display_status_message("Neuronal overview per neuron:", gui_status_table, root)

    try:
        files = sorted(x for x in os.listdir(data.input_folder_name) if x.endswith('.abf'))
        neurons = load_neuron_mapping(data.input_folder_name, files)
        # Convert selected fields from config to list of columns. 
        cols_to_export = get_cols_to_export('main/analysis/output_config/neuronal_overview_config.csv')
        # Only test for spikes if firing properties columns are included
        include_fp = bool(set(cols_to_export) & set(ap1_columns)) if cols_to_export else True
    except Exception as e:
        logging.error(f"--> Errors when reading the neuron mapping")
        logging.error(f"--> Error type: {type(e).__name__}")
        logging.error(f"--> Error message: {e}")
        display_status_message(f"{cross_mark} Could not read the neuron mapping:", gui_status_table, root)
        display_status_message(f"{warning_sign} {type(e).__name__}: {e}", gui_status_table, root)
        return False

    all_successful = True
    row_number = 0
    for neuron, neuron_files in neurons.items():
        logging.info(f"Analyzing neuron {neuron}: {', '.join(neuron_files)}")

        # Sweeps of every file of this neuron
        recordings = []
        for file in neuron_files:
            try:
                data_path = data.input_folder_name + '/' + file
                abf = pyabf.ABF(data_path)
                abf_c = pyabf.ABF(data_path)
                recording = collect_recording_sweeps(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
                recordings.append({'file': file, 'abf': abf, 'abf_c': abf_c, **recording})
            except Exception as e:
                all_successful = False
                logging.error(f"--> {file} left out of neuron {neuron}")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
                display_status_message(f"{cross_mark} {neuron}: {file[:-4]} left out because:", gui_status_table, root)
                display_status_message(f"{warning_sign} {describe_error(e, output_file_name_NO)}", gui_status_table, root)

        if not recordings:
            continue

        files_text = ', '.join(recording['file'][:-4] for recording in recordings)
        try:
            # Generate the row and add it to the excel file
            table, regression, notes = create_grouped_neuronal_overview_table(recordings, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp)
            create_and_add_row_to_excel(final_output_file_name_NO, row_number, neuron, table, cols_to_export,
                                        source_files = [recording['file'] for recording in recordings])
            row_number += 1
            logging.info(f"--> Added successfully to Neuronal Overview table ({files_text})")
            display_status_message(f"{tick_mark} {neuron}" + (f" ({files_text})" if len(recordings) > 1 else ""), gui_status_table, root)
            # Values left blank or calculated another way (also in the log)
            for note in notes:
                display_status_message(f"{note_symbol(note)} {neuron}: {note}", gui_status_table, root)
        except Exception as e:
            all_successful = False
            logging.error(f"--> Errors when adding neuron {neuron} to Neuronal Overview table")
            logging.error(f"--> Error type: {type(e).__name__}")
            logging.error(f"--> Error message: {e}")
            display_status_message(f"{cross_mark} {neuron} ({files_text}) failed because:", gui_status_table, root)
            display_status_message(f"{warning_sign} {describe_error(e, output_file_name_NO)}", gui_status_table, root)
            continue

        # Combined current-voltage plot for neurons with several files
        if data.graph_4_state and len(recordings) > 1 and regression is not None:
            try:
                current_voltage = create_plot_grouped_current_voltage(regression, neuron)
                plot_name = neuron.replace('/', '-').replace(':', '-')
                current_voltage.savefig(folder_path + f"/{plot_name}_combined_current_voltage_linear_regression.png", dpi=300)
                logging.info(f"--> Added combined Current-voltage linear regression plot")
            except Exception as e:
                all_successful = False
                logging.error(f"--> Errors when creating the combined Current-voltage linear regression plot")
                logging.error(f"--> Error type: {type(e).__name__}")
                logging.error(f"--> Error message: {e}")
                display_status_message(f"{cross_mark} {neuron}: combined current-voltage plot failed", gui_status_table, root)
            finally:
                plt.close()

    return all_successful
