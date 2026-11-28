"""
create_tables.py 
Houses all functions used to create table, i.e.,
Neuronal overview table, Action Potential table, and membrane potential table

Input: ABF files,
Output: Tables (pandas dataframes) or errors
"""

import pandas as pd
from ipfx.feature_extractor import SpikeFeatureExtractor, SpikeTrainFeatureExtractor
from efel import getFeatureValues
import numpy as np
import logging

# import warnings
# warnings.filterwarnings("ignore", category=RuntimeWarning)

from utils import verify_negative_sweeps, verify_no_firing_sweeps,\
                verify_protocol_channel, verify_recording_channel, input_resistance_regression,\
                NoNegativeSweepsError, WrongProtocolChannelError, WrongRecordingChannelError
from scipy.signal import butter, filtfilt


#! ----- Action Potential Table - Combination of IPFX and AP table
# IPFX TABLE
def generate_ipfx_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    
    table_1 = pd.DataFrame()
    for_verification_all_currents = []
    for_verification_all_voltages = []
    # Loop function to analyze each voltage and current trace of the file
    for sweep in abf.sweepList:
        # abf.setSweep(sweep)
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)

        time = abf.sweepX
        voltage = abf.sweepY
        current = abf_c.sweepC

        # For verification of protocols
        for_verification_all_currents.extend(current)
        for_verification_all_voltages.append(voltage)
        
        sfx = SpikeFeatureExtractor(start=(stim_start/1000), end=(stim_end/1000), filter=None)
        sfx_results = sfx.process(time, voltage, current)

        stfx = SpikeTrainFeatureExtractor (start=(stim_start/1000), end=(stim_end/1000))
        stfx_results = stfx.process(time, voltage, current, sfx_results)

        # Create a table with the stfx results
        length = len(table_1)

        if stfx_results ['avg_rate'] > 0:
            table_1.loc[length, 'Sweep'] = sweep
            table_1.loc[length, 'First ISI (ms)'] = stfx_results["first_isi"]*1000
            table_1.loc[length, 'Mean ISI (ms)'] = stfx_results["mean_isi"]*1000
            table_1.loc[length, 'ISI CV'] = stfx_results["isi_cv"] #Coefficient of variation

    verify_protocol_channel(for_verification_all_currents)
    verify_recording_channel(for_verification_all_voltages)

    return(table_1)


# Action Potential table
def generate_AP_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):

    # OptionaL Create a table with the results-> what you want to display
    table = pd.DataFrame(columns=[#general
                                 'Sweep', 'Current step (pA)', 'Membrane voltage (mV)', 'N of spikes', 'Latency (ms)','Frequency (Hz)',

                                #Average
                                'Average amplitude (mV)', 'Average peak (mV)', 'Average width (ms)', 'Average half width (ms)','Average threshold (mV)',
                                'Average peak upstroke (V/s)', 'Average peak downstroke (V/s)', 'Average rise rate', 'Average fall rate',
                                'Average rise time (ms)', 'Average fall time (ms)', 'Average AHP abs depth', 'Average AHP time from peak (ms)', 'Average AHP depth from threshold (mV)',

                                 #AP1
                                'AP1 amplitude (mV)', 'AP1 peak (mV)', 'AP1 width (ms)', 'AP1 half width (ms)','AP1 threshold (mV)',
                                'AP1 peak upstroke (V/s)', 'AP1 peak downstroke (V/s)', 'AP1 rise rate', 'AP1 fall rate',
                                'AP1 rise time (ms)', 'AP1 fall time (ms)', 'AHP1 abs depth', 'AHP1 time from peak (ms)', 'AHP1 depth from threshold (mV)',
                
                                #AP2
                                'AP2 amplitude (mV)', 'AP2 peak (mV)', 'AP2 width (ms)', 'AP2 half width (ms)','AP2 threshold (mV)',
                                'AP2 peak upstroke (V/s)', 'AP2 peak downstroke (V/s)', 'AP2 rise rate', 'AP2 fall rate',
                                'AP2 rise time (ms)', 'AP2 fall time (ms)', 'AHP2 abs depth', 'AHP2 time from peak (ms)', 'AHP2 depth from threshold (mV)',
                                    
                                #APsL
                                'APsL amplitude (mV)', 'APsL peak (mV)', 'APsL width (ms)', 'APsL half width (ms)','APsL threshold (mV)',
                                'APsL peak upstroke (V/s)', 'APsL peak downstroke (V/s)', 'APsL rise rate', 'APsL fall rate',
                                'APsL rise time (ms)', 'APsL fall time (ms)', 'AHPsL abs depth', 'AHPsL time from peak (ms)', 'AHPsL depth from threshold (mV)',
                                    
                                #APL
                                'APL amplitude (mV)', 'APL peak (mV)', 'APL width (ms)', 'APL half width (ms)','APL threshold (mV)',
                                'APL peak upstroke (V/s)', 'APL peak downstroke (V/s)', 'APL rise rate', 'APL fall rate',
                                'APL rise time (ms)', 'APL fall time (ms)', 'AHPL abs depth', 'AHPL time from peak (ms)', 'AHPL depth from threshold (mV)',
                                # # AP1/APL    
                                'Amplitude AP1/APL', 'Peak AP1/APL', 'Half width AP1/APL'])

    for sweep in abf.sweepList:
        # abf.setSweep(sweep)
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)

        
        # Defines a trace and region of analysis
        trace = {'T': abf.sweepX*1000, # convert to ms
                 'V': abf.sweepY,
                 'I': abf_c.sweepC,
                 'stim_start' : [stim_start],
                 'stim_end' : [stim_end]}
        traces = [trace]

        # Optional: Current step values
        # currents = [] # Current value between t1 and t2 (ms) for each step
        t1 = int(t1_c*abf.dataPointsPerMs) 
        t2 = int(t2_c*abf.dataPointsPerMs)
        current_mean = np.average(abf_c.sweepC[t1:t2])

        # Define the output features
        # Or use instead efel.getMeanFeatureValues() to get mean values

        feature_values = getFeatureValues(traces,
                                           ['AP_amplitude', 'peak_voltage', 'AP_width', 'AP_duration_half_width',
                                            'spike_half_width', 'AP_fall_time',
                                            'AP_begin_voltage', 'AP_peak_upstroke', 'AP_peak_downstroke',
                                            'AP_rise_rate', 'AP_begin_indices','AHP_time_from_peak',
                                            'AP_fall_rate','AP_rise_time','AP_phaseslope','AHP_depth_abs',
                                            'AHP_depth','AP_duration_half_width', 
                                            'Spikecount', 'AHP_depth_abs_slow',
                                            'time_to_first_spike', 'AP2_AP1_diff', 'AP2_AP1_peak_diff', 'min_AHP_values', 
                                            'min_voltage_between_spikes', 'mean_frequency', 'mean_AP_amplitude', 
                                             'peak_indices', 'steady_state_voltage_stimend'],
                                             raise_warnings=None)[0] # If true, returns warnings (e.g. no spikes in trace)
        
        if feature_values["AP_amplitude"] is not None: 

            length = len(table)
            table.loc[length, 'Sweep'] = sweep # if you want only one put =1, 2 ...
            table.loc[length, 'Current step (pA)'] = current_mean
            table.loc[length, 'N of spikes'] = feature_values['Spikecount']
            table.loc[length, 'Latency (ms)'] = feature_values['time_to_first_spike']
            table.loc[length, 'Frequency (Hz)'] =  (table.loc[length, 'N of spikes']/(stim_end-stim_start)*1000)
            table.loc[length, 'Membrane voltage (mV)'] = feature_values['steady_state_voltage_stimend']
    

            #AP1
            if len(feature_values['AP_amplitude']) > 0:

                #AP average
                table.loc[length, 'Average amplitude (mV)'] = feature_values['AP_amplitude'].mean() # [0] returns values of first action potential, [1], for 2nd, etc. 
                table.loc[length, 'Average peak (mV)'] = feature_values['peak_voltage'].mean()
                table.loc[length, 'Average width (ms)'] = feature_values['AP_width'].mean()   
                table.loc[length, 'Average half width (ms)'] = feature_values['spike_half_width'].mean()
                table.loc[length, 'Average threshold (mV)'] = feature_values['AP_begin_voltage'].mean()
                table.loc[length, 'Average peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'].mean()
                table.loc[length, 'Average peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'].mean()
                table.loc[length, 'Average rise rate'] = feature_values['AP_rise_rate'].mean()
                table.loc[length, 'Average fall rate'] = feature_values['AP_fall_rate'].mean()
                table.loc[length, 'Average rise time (ms)'] = feature_values['AP_rise_time'].mean()
                table.loc[length, 'Average fall time (ms)'] = feature_values['AP_fall_time'].mean()
                table.loc[length, 'Average AHP abs depth'] = feature_values['AHP_depth_abs'].mean()
                table.loc[length, 'Average AHP time from peak (ms)'] = feature_values['AHP_time_from_peak'].mean()
                table.loc[length, 'Average AHP depth from threshold (mV)'] = (feature_values['AHP_depth_abs'].mean() - feature_values['AP_begin_voltage'].mean()) 
                
                # AP1
                table.loc[length, 'AP1 amplitude (mV)'] = list(feature_values['AP_amplitude'])[0] # [0] returns values of first action potential, [1], for 2nd, etc. 
                table.loc[length, 'AP1 peak (mV)'] = feature_values['peak_voltage'][0]
                table.loc[length, 'AP1 width (ms)'] = feature_values['AP_width'][0]                    
                table.loc[length, 'AP1 half width (ms)'] = feature_values['spike_half_width'][0]
                table.loc[length, 'AP1 threshold (mV)'] = feature_values['AP_begin_voltage'][0]
                table.loc[length, 'AP1 peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'][0]
                table.loc[length, 'AP1 peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'][0]
                table.loc[length, 'AP1 rise rate'] = feature_values['AP_rise_rate'][0]
                table.loc[length, 'AP1 fall rate'] = feature_values['AP_fall_rate'][0]
                table.loc[length, 'AP1 rise time (ms)'] = feature_values['AP_rise_time'][0]
                table.loc[length, 'AP1 fall time (ms)'] = feature_values['AP_fall_time'][0]
                table.loc[length, 'AHP1 abs depth'] = feature_values['AHP_depth_abs'][0]
                table.loc[length, 'AHP1 time from peak (ms)'] = feature_values['AHP_time_from_peak'][0] 
                table.loc[length, 'AHP1 depth from threshold (mV)'] = (feature_values['AHP_depth_abs'] [0] - feature_values['AP_begin_voltage'] [0]) 
                    

            #AP2
            if len(feature_values['AP_amplitude']) > 1:
                table.loc[length, 'AP2 amplitude (mV)'] = list(feature_values['AP_amplitude'])[1] # [0] returns values of first action potential, [1], for 2nd, etc. 
                table.loc[length, 'AP2 peak (mV)'] = feature_values['peak_voltage'][1]
                table.loc[length, 'AP2 width (ms)'] = feature_values['AP_width'][1]                    
                table.loc[length, 'AP2 half width (ms)'] = feature_values['spike_half_width'][1]
                table.loc[length, 'AP2 threshold (mV)'] = feature_values['AP_begin_voltage'][1]
                table.loc[length, 'AP2 peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'][1]
                table.loc[length, 'AP2 peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'][1]
                table.loc[length, 'AP2 rise rate'] = feature_values['AP_rise_rate'][1]
                table.loc[length, 'AP2 fall rate'] = feature_values['AP_fall_rate'][1]
                table.loc[length, 'AP2 rise time (ms)'] = feature_values['AP_rise_time'][1]
                table.loc[length, 'AP2 fall time (ms)'] = feature_values['AP_fall_time'][1]
                table.loc[length, 'AHP2 abs depth'] = feature_values['AHP_depth_abs'][1]
                #table.loc[length, 'AHP1_depth'] = feature_values['AHP_depth'][0] 
                table.loc[length, 'AHP2 time from peak (ms)'] = feature_values['AHP_time_from_peak'][1] 
                table.loc[length, 'AHP2 depth from threshold (mV)'] = (feature_values['AHP_depth_abs'] [1] - feature_values['AP_begin_voltage'] [1])
                
            else:
                table.loc[length, 'AP2 amplitude (mV)'] = None


           #APsL
            if len(feature_values['AP_amplitude']) > 2: 
                table.loc[length, 'APsL amplitude (mV)'] = list(feature_values['AP_amplitude'])[-2] # [0] returns values of first action potential, [1], for 2nd, etc. 
                table.loc[length, 'APsL peak (mV)'] = feature_values['peak_voltage'][-2]
                table.loc[length, 'APsL width (ms)'] = feature_values['AP_width'][-2]                    
                table.loc[length, 'APsL half width (ms)'] = feature_values['spike_half_width'][-2]
                table.loc[length, 'APsL threshold (mV)'] = feature_values['AP_begin_voltage'][-2]
                table.loc[length, 'APsL peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'][-2]
                table.loc[length, 'APsL peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'][-2]
                table.loc[length, 'APsL rise rate'] = feature_values['AP_rise_rate'][-2]
                table.loc[length, 'APsL fall rate'] = feature_values['AP_fall_rate'][-2]
                table.loc[length, 'APsL rise time (ms)'] = feature_values['AP_rise_time'][-2]
                table.loc[length, 'APsL fall time (ms)'] = feature_values['AP_fall_time'][-2]

                table.loc[length, 'AHPsL abs depth'] = feature_values['AHP_depth_abs'][-2]
                table.loc[length, 'AHPsL time from peak (ms)'] = feature_values['AHP_time_from_peak'][-2] 
                table.loc[length, 'AHPsL depth from threshold (mV)'] = (feature_values['AHP_depth_abs'] [-2] - feature_values['AP_begin_voltage'] [-2])
                
            #AP last
            if len(feature_values['AP_amplitude']) > 2:
                table.loc[length, 'APL amplitude (mV)'] = list(feature_values['AP_amplitude'])[-1] # [0] returns values of first action potential, [1], for 2nd, etc. 
                table.loc[length, 'APL peak (mV)'] = feature_values['peak_voltage'][-1]
                table.loc[length, 'APL width (ms)'] = feature_values['AP_width'][-1] 
                table.loc[length, 'APL half width (ms)'] = feature_values['spike_half_width'][-1]
                table.loc[length, 'APL threshold (mV)'] = feature_values['AP_begin_voltage'][-1]
                table.loc[length, 'APL peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'][-1]
                table.loc[length, 'APL peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'][-1]
                table.loc[length, 'APL rise rate'] = feature_values['AP_rise_rate'][-1]
                table.loc[length, 'APL fall rate'] = feature_values['AP_fall_rate'][-1]
                table.loc[length, 'APL rise time (ms)'] = feature_values['AP_rise_time'][-1]
                table.loc[length, 'APL fall time (ms)'] = feature_values['AP_fall_time'][-1]

                table.loc[length, 'AHPL abs depth'] = feature_values['AHP_depth_abs'][-1]
                table.loc[length, 'AHPL time from peak (ms)'] = feature_values['AHP_time_from_peak'][-1] 
                table.loc[length, 'AHPL depth from threshold (mV)'] = (feature_values['AHP_depth_abs'] [-1] - feature_values['AP_begin_voltage'] [-1])

            else:
                    table.loc[length, 'APL amplitude (mV)'] = None
                    
            # Comparisons
            if len(feature_values['AP_amplitude']) > 2:
                table.loc[length, 'Amplitude AP1/APL'] = (feature_values['AP_amplitude'][0] / feature_values['AP_amplitude'][-1])
                table.loc[length, 'Peak AP1/APL'] = (feature_values['peak_voltage'][0] / feature_values['peak_voltage'][-1])
                table.loc[length, 'Half width AP1/APL'] = (feature_values['spike_half_width'][0] / feature_values['spike_half_width'][-1])

    return table 

def merge_ipfx_ap_tables(ipfx_table, ap_table):
    table_final = pd.merge(ipfx_table, ap_table, on='Sweep')
    return(table_final)


#! ----- Membrane Potential Table 
def generate_membrane_potential_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    
    table_m=pd.DataFrame()
    for_verification_all_currents = []
    for_verification_all_voltages = []

    for sweep in abf.sweepList: #[0:num_of_traces]:  # To select a range of traces
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)

        # Defines a trace and region of analysis
        trace = {'T': abf.sweepX*1000, #convert to ms
                 'V': abf.sweepY,
                 'I': abf_c.sweepC,
                 'stim_start' : [stim_start],
                 'stim_end' : [stim_end]}
        traces = [trace]
        
        # For verification of protocols
        for_verification_all_currents.extend(abf_c.sweepC)
        for_verification_all_voltages.append(abf.sweepY)

        # currents = [] # Current value between t1 and t2 (ms) for each step
        t1 = int(t1_c*abf.dataPointsPerMs) 
        t2 = int(t2_c*abf.dataPointsPerMs)
        current_mean = np.average(abf_c.sweepC[t1:t2])

        # Output features
        feature_values = getFeatureValues(traces,
                                               ['voltage', 'steady_state_voltage_stimend', 
                                                'current', 'time_constant', 'voltage_base',
                                                'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                                                'sag_ratio2', 'AP_amplitude'],
                                               raise_warnings=None)[0] # If true, returns warnings
        
        length = len(table_m)
        
        if feature_values["AP_amplitude"] is None: 
            table_m.loc[length, 'Sweep'] = sweep
            table_m.loc[length, 'Current (pA)'] = current_mean # [] to select the rows of current step
            table_m.loc[length, 'Voltage base (mV)'] = feature_values['voltage_base'][0]
            table_m.loc[length, 'Membrane voltage (mV)'] = feature_values['steady_state_voltage_stimend'][0]
            table_m.loc[length, 'Time constant (ms)'] = feature_values['time_constant']
            # Input resistance from the voltage change relative to baseline: (Membrane voltage - Voltage base) / Current, mV/pA = GOhm
            delta_v = table_m.loc[length, 'Membrane voltage (mV)'] - table_m.loc[length, 'Voltage base (mV)']
            table_m.loc[length, 'Input resistance (Gohm)'] = delta_v / table_m.loc[length, 'Current (pA)']
            table_m.loc[length, 'Capacitance (pF)'] = (table_m.loc[length, 'Time constant (ms)']/table_m.loc[length, 'Input resistance (Gohm)'])
            table_m.loc[length, 'Decay time constant (ms)'] = feature_values['decay_time_constant_after_stim']
            table_m.loc[length, 'Sag amplitude (mV)'] = feature_values['sag_amplitude']
            table_m.loc[length, 'Sag ratio'] = feature_values['sag_ratio2'] if feature_values['sag_amplitude'] else None
            table_m.loc[length, 'Sag time constant (ms)'] = feature_values['sag_time_constant']
        
        elif feature_values["AP_amplitude"] is not None: 
            
            if len(feature_values['AP_amplitude']) < 1:
                table_m.loc[length, 'Sweep'] = sweep
                table_m.loc[length, 'Current (pA)'] = current_mean # [] to select the rows of current step
                table_m.loc[length, 'Voltage base (mV)'] = feature_values['voltage_base'][0]
                table_m.loc[length, 'Membrane voltage (mV)'] = feature_values['steady_state_voltage_stimend'][0]
                table_m.loc[length, 'Time constant (ms)'] = feature_values['time_constant']
                # Input resistance from the voltage change relative to baseline: (Membrane voltage - Voltage base) / Current, mV/pA = GOhm
                delta_v = table_m.loc[length, 'Membrane voltage (mV)'] - table_m.loc[length, 'Voltage base (mV)']
                table_m.loc[length, 'Input resistance (Gohm)'] = delta_v / table_m.loc[length, 'Current (pA)']
                table_m.loc[length, 'Capacitance (pF)'] = (table_m.loc[length, 'Time constant (ms)']/table_m.loc[length, 'Input resistance (Gohm)'])
                table_m.loc[length, 'Decay time constant (ms)'] = feature_values['decay_time_constant_after_stim']
                table_m.loc[length, 'Sag amplitude (mV)'] = feature_values['sag_amplitude']
                table_m.loc[length, 'Sag ratio'] = feature_values['sag_ratio2'] if feature_values['sag_amplitude'] else None
                table_m.loc[length, 'Sag time constant (ms)'] = feature_values['sag_time_constant']

    #  Run Verifications
    verify_protocol_channel(for_verification_all_currents)
    verify_negative_sweeps(for_verification_all_currents)
    verify_recording_channel(for_verification_all_voltages)

    return table_m


#! ----- Neuronal overview helpers
membrane_overview_columns = ['Resting membrane potential (mV)', 'Sag amplitude (mV)', 'Sag ratio',
                             'Membrane Input Restance (GOhm)', 'Membrane time constant (ms)', 'Membrane capacitance (pF)']

ap1_overview_columns = ['Rheobase (pA)', 'AP1 Latency (ms)', 'AP1 amplitude (mV)', 'AP1 peak (mV)', 'AP1 width (ms)',
                        'AP1 half width (ms)', 'AP1 threshold (mV)', 'AP1 peak upstroke (V/s)', 'AP1 peak downstroke (V/s)',
                        'AP1 rise rate', 'AP1 fall rate', 'AP1 rise time (ms)', 'AP1 fall time (ms)', 'AHP1 abs depth',
                        'AHP1 time from peak (ms)', 'AHP1 depth from threshold (mV)']


def is_settings_error(e) -> bool:
    """Wrong channels or protocol times make every value wrong - these errors stop the file instead of leaving one value blank"""
    if isinstance(e, (WrongProtocolChannelError, WrongRecordingChannelError)):
        return True
    message = str(e)
    return "outside of time range" in message or "stim_end needs to be larger than stim_start" in message


def describe_failure(e) -> str:
    """Short reason for a measurement that was left blank"""
    if isinstance(e, NoNegativeSweepsError):
        return "no negative current step without action potentials"
    if isinstance(e, TypeError) and "NoneType" in str(e):
        return "eFEL could not measure it in this recording"
    return f"{type(e).__name__}: {e}"


def verify_overview_channels(abf, abf_c, channel, channel_c):
    """Checks the recording and protocol channels on all sweeps (same checks as the tables)"""
    for_verification_all_currents = []
    for_verification_all_voltages = []
    for sweep in abf.sweepList:
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)
        for_verification_all_currents.extend(abf_c.sweepC)
        for_verification_all_voltages.append(abf.sweepY)
    verify_protocol_channel(for_verification_all_currents)
    verify_recording_channel(for_verification_all_voltages)


def sweep_time_constant(abf, abf_c, sweep, channel, channel_c, stim_start, stim_end, filtered = False):
    """eFEL time constant of one sweep (None if it can't be fitted), and whether the sweep has action potentials.
    filtered: fit a copy of the voltage low-pass filtered at 1 kHz (4th order Butterworth, applied forwards and
    backwards so there is no time shift) - for recordings too noisy for eFEL to find the voltage decay"""
    abf.setSweep(sweep, channel = channel)
    abf_c.setSweep(sweep, channel = channel_c)
    voltage = abf.sweepY
    if filtered:
        b, a = butter(4, 1000/(abf.dataRate/2))
        voltage = filtfilt(b, a, voltage)
    # Defines a trace and region of analysis
    trace = {'T': abf.sweepX*1000, #convert to ms
            'V': voltage,
            'I': abf_c.sweepC,
            'stim_start' : [stim_start],
            'stim_end' : [stim_end]}
    feature_values = getFeatureValues([trace],
                                      ['voltage', 'steady_state_voltage_stimend', 
                                       'current', 'time_constant', 'voltage_base',
                                       'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                                       'sag_ratio2', 'AP_amplitude'],
                                      raise_warnings=None)[0] # If true, returns warnings
    time_constant = feature_values['time_constant']
    time_constant = None if time_constant is None or np.isnan(time_constant[0]) else float(time_constant[0])
    has_action_potentials = feature_values['AP_amplitude'] is not None and len(feature_values['AP_amplitude']) > 0
    return time_constant, has_action_potentials


def overview_time_constant(recordings, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    """
    Membrane time constant for the neuronal overview, from one recording or several recordings of the same neuron.
    recordings: list of (file name or None, abf, abf_c). The first option that gives a value is used:
      1. raw trace, sweeps without action potentials between -50 and -40 pA (mean of the fits that succeed)
      2. raw trace, the next smaller negative step (the current closest to -40 pA with -40 < I < 0)
      3. 1 kHz low-pass filtered trace, the -50 to -40 pA sweeps
      4. 1 kHz low-pass filtered trace, the smaller negative step
      5. left blank
    Returns the time constant (or None), the option used (1-5) and a description for the log
    """
    # Current, action potentials and raw time constant of every sweep
    sweeps = []
    for file_name, abf, abf_c in recordings:
        t1 = int(t1_c*abf.dataPointsPerMs) 
        t2 = int(t2_c*abf.dataPointsPerMs)
        for sweep in abf.sweepList:
            abf_c.setSweep(sweep, channel = channel_c)
            current_mean = np.average(abf_c.sweepC[t1:t2])
            time_constant, has_action_potentials = sweep_time_constant(abf, abf_c, sweep, channel, channel_c, stim_start, stim_end)
            if not has_action_potentials:
                sweeps.append({'file': file_name, 'abf': abf, 'abf_c': abf_c, 'sweep': sweep,
                               'current': current_mean, 'raw': time_constant})

    window_sweeps = [sweep for sweep in sweeps if -50 <= sweep['current'] <= -40]
    smaller_currents = [round(sweep['current']) for sweep in sweeps if -40 < sweep['current'] < 0]
    smaller_step = min(smaller_currents) if smaller_currents else None
    smaller_sweeps = [sweep for sweep in sweeps if -40 < sweep['current'] < 0 and round(sweep['current']) == smaller_step]

    def describe(group):
        return ', '.join((f"{sweep['file'][:-4]} " if sweep['file'] else "") + f"sweep {sweep['sweep']} ({sweep['current']:.0f} pA)" for sweep in group)

    def fit(group, filtered):
        values = []
        for sweep in group:
            if filtered:
                try:
                    time_constant, _ = sweep_time_constant(sweep['abf'], sweep['abf_c'], sweep['sweep'], channel, channel_c, stim_start, stim_end, filtered = True)
                except Exception:
                    time_constant = None
            else:
                time_constant = sweep['raw']
            if time_constant is not None:
                values.append(time_constant)
        return np.mean(values) if values else None

    window_text = f"-50 to -40 pA: {describe(window_sweeps)}" if window_sweeps else "-50 to -40 pA: no sweep without action potentials"
    smaller_text = f"smaller step {smaller_step} pA: {describe(smaller_sweeps)}" if smaller_sweeps else "no smaller negative step (-40 to 0 pA)"
    options = [(1, "raw", window_sweeps, False, window_text),
               (2, "raw", smaller_sweeps, False, smaller_text),
               (3, "1 kHz low-pass filtered", window_sweeps, True, window_text),
               (4, "1 kHz low-pass filtered", smaller_sweeps, True, smaller_text)]
    failed = []
    for option, trace_type, group, filtered, text in options:
        if group:
            time_constant = fit(group, filtered)
            if time_constant is not None:
                description = f"option {option} of 5 - {trace_type}, {text}"
                if failed:
                    description += f" (not used: {'; '.join(failed)})"
                return time_constant, option, description
            failed.append(f"{trace_type} {text.split(':')[0]} could not be fitted")
        elif text not in failed:
            failed.append(text)
    return None, 5, f"option 5 of 5 - left blank ({'; '.join(failed)})"


#! ----- Neuronal overview Table - Combination of Membrane, IPFX, AP table
def generate_neuronal_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp):
    """
    Error test - Within get_slope_for_input_resistance and initialize_overview_table (Protocol and recording channel)
   
    Warning test - are_there_spikes resides inside add_api_data (Checks for action potentials in sweeps)
    """
    
    def get_slope_for_input_reistance(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
        # Create results table 
        table_ir = pd.DataFrame()

        #! Verifies recording and protocol channel
        for_verification_all_currents = []
        for_verification_all_voltages = []

        for sweep in abf.sweepList:
            # abf.setSweep(sweep)
            abf.setSweep(sweep, channel = channel)
            abf_c.setSweep(sweep, channel = channel_c)
            voltage = abf.sweepY
            current = abf_c.sweepC

            # Define the variables and region of analysis
            trace = {'T': abf.sweepX*1000, 
                    'V': abf.sweepY,
                    'stim_start': [stim_start],
                    'stim_end': [stim_end]} 
            traces = [trace]

            # For verification of protocols
            for_verification_all_currents.extend(abf_c.sweepC)
            for_verification_all_voltages.append(abf.sweepY)

            # Optional: Current step values
            t1 = int(t1_c*abf.dataPointsPerMs) 
            t2 = int(t2_c*abf.dataPointsPerMs)
            current_mean = np.average(abf_c.sweepC[t1:t2])
        
            feature_values = getFeatureValues(traces,
                                                    ['voltage', 'steady_state_voltage_stimend', 
                                                        'current', 'time_constant', 'voltage_base',
                                                        'sag_amplitude', 
                                                        'sag_ratio1', 'AP_amplitude'],
                                                    raise_warnings=None)[0] # If true, returns warnings
        
            length = len(table_ir)

            # Only hyperpolarizing (negative current) sweeps without action potentials are used for the input resistance
            if feature_values["AP_amplitude"] is None and current_mean < 0:
                table_ir.loc[length, 'Sweep'] = sweep
                table_ir.loc[length, 'delta_v'] = feature_values['steady_state_voltage_stimend'][0] - feature_values['voltage_base'][0]
                table_ir.loc[length, 'current_pA'] = current_mean # [] to select the rows of current step
            elif feature_values["AP_amplitude"] is not None:
                if len(feature_values['AP_amplitude']) < 1 and current_mean < 0:
                    table_ir.loc[length, 'Sweep'] = sweep
                    table_ir.loc[length, 'delta_v'] = feature_values['steady_state_voltage_stimend'][0] - feature_values['voltage_base'][0]
                    table_ir.loc[length, 'current_pA'] = current_mean # [] to select the rows of current step

        verify_protocol_channel(for_verification_all_currents)
        verify_negative_sweeps(for_verification_all_currents)
        verify_recording_channel(for_verification_all_voltages)

        current = table_ir["current_pA"].to_list() if len(table_ir) else []
        delta_v = table_ir["delta_v"].to_list() if len(table_ir) else []

        # Linear regression of the voltage change (steady state - baseline of the same sweep) on the current
        m, b = input_resistance_regression(current, delta_v)
        if len(set(current)) < 2:
            logging.info(f"--> Only one negative current step ({current[0]:.0f} pA) - input resistance is dV/I")

        return m
    
    def initialize_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, slope_of_input_resistance):
        # Overview table    
        table = pd.DataFrame(index = [0])

        def get_sweep_features(sweep):
            abf.setSweep(sweep, channel = channel)
            abf_c.setSweep(sweep, channel = channel_c)
            # Defines a trace and region of analysis
            trace = {'T': abf.sweepX*1000, #convert to ms
                    'V': abf.sweepY,
                    'I': abf_c.sweepC,
                    'stim_start' : [stim_start],
                    'stim_end' : [stim_end]}
            traces = [trace]

            # Output features
            return getFeatureValues(traces,
                                    ['voltage', 'steady_state_voltage_stimend',
                                        'current', 'time_constant', 'voltage_base',
                                        'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                                        'sag_ratio2', 'AP_amplitude'],
                                    raise_warnings=None)[0] # If true, returns warnings

        length = 0

        # Resting membrane potential is taken from the first sweep
        first_sweep = abf.sweepList[0]
        rmp_feature_values = None
        try:
            rmp_feature_values = get_sweep_features(first_sweep)
            table.loc[length, 'Resting membrane potential (mV)'] = rmp_feature_values['voltage_base'][0]
        except Exception as e:
            leave_blank(table, ['Resting membrane potential (mV)'], "Resting membrane potential", e)

        # SAG is measured on the most hyperpolarized sweep, i.e. the sweep with the lowest injected current
        try:
            t1 = int(t1_c*abf.dataPointsPerMs)
            t2 = int(t2_c*abf.dataPointsPerMs)
            sweep_currents = []
            for sweep in abf.sweepList:
                abf_c.setSweep(sweep, channel = channel_c)
                sweep_currents.append((sweep, np.average(abf_c.sweepC[t1:t2])))
            sag_sweep, sag_sweep_current = min(sweep_currents, key = lambda x: x[1])
            logging.info(f"--> Sag measured on sweep {sag_sweep} ({sag_sweep_current:.0f} pA)")

            if sag_sweep == first_sweep and rmp_feature_values is not None:
                sag_feature_values = rmp_feature_values
            else:
                sag_feature_values = get_sweep_features(sag_sweep)

            table.loc[length, 'Sag amplitude (mV)'] = sag_feature_values['sag_amplitude']
            table.loc[length, 'Sag ratio'] = sag_feature_values['sag_ratio2'] if sag_feature_values['sag_amplitude'] is not None else None
        except Exception as e:
            leave_blank(table, ['Sag amplitude (mV)', 'Sag ratio'], "Sag amplitude and sag ratio", e)

        # Add input res (None if it could not be calculated)
        table.loc[length, 'Membrane Input Restance (GOhm)'] = slope_of_input_resistance

        return table
        
    def add_membrane_time_constant(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, overview_table, slope_of_input_resistance):
        # Sweeps with -50 <= current <= -40 pA, with fallbacks if there are none or they can't be fitted (overview_time_constant)
        try:
            membrane_time_constant, option, description = overview_time_constant([(None, abf, abf_c)], channel, channel_c, t1_c, t2_c, stim_start, stim_end)
        except Exception as e:
            if is_settings_error(e):
                raise
            membrane_time_constant, option, description = None, 5, f"option 5 of 5 - left blank ({describe_failure(e)})"

        logging.info(f"--> Membrane time constant: {description}")
        if option > 1:
            notes.append(f"Membrane time constant: {description}")
        overview_table.loc[0,'Membrane time constant (ms)'] = membrane_time_constant

        if membrane_time_constant is not None and slope_of_input_resistance is not None:
            overview_table.loc[0,'Membrane capacitance (pF)'] = membrane_time_constant/slope_of_input_resistance
        else:
            overview_table.loc[0,'Membrane capacitance (pF)'] = None
            if membrane_time_constant is not None:
                notes.append("Membrane capacitance left blank (no input resistance)")
                logging.warning("--> Membrane capacitance left blank (no input resistance)")
    
        return overview_table
    
    def add_ap1_data(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, table):
       
        def are_there_spikes(abf,abf_c, stim_start, stim_end):
            """ This function tests for sweeps with action potentials"""
            # --------------------------------------------------------------------------------
            sfx = SpikeFeatureExtractor(start=(stim_start/1000), end=(stim_end/1000), filter=None)
            sfx_results = sfx.process(abf.sweepX, abf.sweepY, abf_c.sweepC)

            stfx = SpikeTrainFeatureExtractor (start=(stim_start/1000), end=(stim_end/1000))
            stfx_results = stfx.process(abf.sweepX, abf.sweepY, abf_c.sweepC, sfx_results)

            if not stfx_results['avg_rate'] > 0:
                return False
            else:
                return True
            
        # ADD AP1 data for the overview   
        # Rheobase is the lowest current with action potentials - protocols may also run from high to low currents
        rheobase_current = None
        for sweep in abf.sweepList:  # To select a range of traces
            abf.setSweep(sweep, channel = channel)
            abf_c.setSweep(sweep, channel = channel_c)
            # Defines a trace and region of analysis
            trace = {'T': abf.sweepX*1000, #convert to ms
                    'V': abf.sweepY,
                    'I': abf_c.sweepC,
                    'stim_start' : [stim_start],
                    'stim_end' : [stim_end]}
            traces = [trace]

            t1 = int(t1_c*abf.dataPointsPerMs) 
            t2 = int(t2_c*abf.dataPointsPerMs)
            current_mean = np.average(abf_c.sweepC[t1:t2])

            # A sweep with the same or a higher current can't lower the rheobase
            if rheobase_current is not None and current_mean >= rheobase_current:
                continue

            feature_values = getFeatureValues(traces,
                                                ['voltage', 'steady_state_voltage_stimend', 
                                                    'current', 'time_constant', 'voltage_base',
                                                    'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                                                    'sag_ratio2', 'AP_amplitude', 'peak_voltage', 'AP_width', 'AP_duration_half_width',
                                                    'spike_half_width', 'AP_fall_time',
                                                    'AP_begin_voltage', 'AP_peak_upstroke', 'AP_peak_downstroke',
                                                    'AP_rise_rate', 'AP_begin_indices','AHP_time_from_peak',
                                                    'AP_fall_rate','AP_rise_time','AP_phaseslope','AHP_depth_abs',
                                                    'AHP_depth','AP_duration_half_width', 
                                                    'Spikecount', 'AHP_depth_abs_slow',
                                                    'time_to_first_spike', 'AP2_AP1_diff', 'AP2_AP1_peak_diff', 'min_AHP_values', 
                                                    'min_voltage_between_spikes', 'mean_frequency', 'mean_AP_amplitude', 
                                                    'peak_indices'],
                                                raise_warnings=None)[0] # If true, returns warnings


            if feature_values['AP_amplitude'] is not None:
                if len(feature_values['AP_amplitude']) > 0 and current_mean >= 0:
                    
                    # --------------------------------------------------------------------------------
                    if are_there_spikes(abf,abf_c, stim_start, stim_end):
                        rheobase_current = current_mean
                        table.loc[0, 'Rheobase (pA)'] = current_mean
                        table.loc[0, 'AP1 Latency (ms)'] = feature_values['time_to_first_spike'][0]
                        table.loc[0, 'AP1 amplitude (mV)'] = list(feature_values['AP_amplitude'])[0] # [0] returns values of first action potential, [1], for 2nd, etc. 
                        table.loc[0, 'AP1 peak (mV)'] = feature_values['peak_voltage'][0]
                        table.loc[0, 'AP1 width (ms)'] = feature_values['AP_width'][0]    
                        table.loc[0, 'AP1 half width (ms)'] = feature_values['spike_half_width'][0]
                        table.loc[0, 'AP1 threshold (mV)'] = feature_values['AP_begin_voltage'][0]
                        table.loc[0, 'AP1 peak upstroke (V/s)'] = feature_values['AP_peak_upstroke'][0]
                        table.loc[0, 'AP1 peak downstroke (V/s)'] = feature_values['AP_peak_downstroke'][0]
                        table.loc[0,'AP1 rise rate'] = feature_values['AP_rise_rate'][0]
                        table.loc[0, 'AP1 fall rate'] = feature_values['AP_fall_rate'][0]
                        table.loc[0, 'AP1 rise time (ms)'] = feature_values['AP_rise_time'][0]
                        table.loc[0, 'AP1 fall time (ms)'] = feature_values['AP_fall_time'][0]
                        table.loc[0, 'AHP1 abs depth'] = feature_values['AHP_depth_abs'][0]
                        table.loc[0, 'AHP1 time from peak (ms)'] = feature_values['AHP_time_from_peak'][0] 
                        table.loc[0, 'AHP1 depth from threshold (mV)'] = (feature_values['AHP_depth_abs'] [0] - feature_values['AP_begin_voltage'] [0])
                        
                    elif rheobase_current is None:
                        table.loc[0, 'Rheobase (pA)'] = None
                        table.loc[0, 'AP1 Latency (ms)'] = None
                        table.loc[0, 'AP1 amplitude (mV)'] = None 
                        table.loc[0, 'AP1 peak (mV)'] = None
                        table.loc[0, 'AP1 width (ms)'] = None 
                        table.loc[0, 'AP1 half width (ms)'] = None
                        table.loc[0, 'AP1 threshold (mV)'] = None
                        table.loc[0, 'AP1 peak upstroke (V/s)'] = None
                        table.loc[0, 'AP1 peak downstroke (V/s)'] = None
                        table.loc[0,'AP1 rise rate'] = None
                        table.loc[0, 'AP1 fall rate'] = None
                        table.loc[0, 'AP1 rise time (ms)'] = None
                        table.loc[0, 'AP1 fall time (ms)'] = None
                        table.loc[0, 'AHP1 abs depth'] = None
                        table.loc[0, 'AHP1 time from peak (ms)'] = None
                        table.loc[0, 'AHP1 depth from threshold (mV)'] = None
                        continue
        
        # If this value is missing -> Implies there were no sweeps with actin potentials
        if 'Rheobase (pA)' not in table.columns or pd.isnull(table.loc[0, 'Rheobase (pA)']):
            for column in ap1_overview_columns:
                table.loc[0, column] = None
            logging.warning(f"--> There were no sweeps with action potentials")
            notes.append("Rheobase and AP1 values left blank (no sweep with action potentials)")

        return table

    # Measurements left blank or calculated another way - shown in the log and the status window
    notes = []

    def leave_blank(table, columns, measurement, e):
        """One measurement failed: leave its cells blank and note why, so the rest of the row is still added.
        Wrong channels or protocol times stop the file, as every value would be wrong"""
        if is_settings_error(e):
            raise e
        for column in columns:
            table.loc[0, column] = None
        note = f"{measurement} left blank ({describe_failure(e)})"
        logging.warning(f"--> {note}")
        notes.append(note)

    # Verify recording and protocol channel (all sweeps)
    verify_overview_channels(abf, abf_c, channel, channel_c)

    # Calculate slope of input resistance
    try:
        slope_of_input_resistance  = get_slope_for_input_reistance(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
    except Exception as e:
        if is_settings_error(e):
            raise
        slope_of_input_resistance = None
        note = f"Input resistance left blank ({describe_failure(e)})"
        logging.warning(f"--> {note}")
        notes.append(note)
    # Create initial table: resting membrane potential, SAG and input resistance
    overview_table = initialize_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, slope_of_input_resistance)
    # Expnad table by adding membrane time constant
    overview_table_expanded = add_membrane_time_constant(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, overview_table, slope_of_input_resistance)

    # Add AP1 data to complete table
    if include_fp:
        try:
            finalized_table = add_ap1_data(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, overview_table_expanded)
        except Exception as e:
            finalized_table = overview_table_expanded
            leave_blank(finalized_table, ap1_overview_columns, "Rheobase and AP1 values", e)
    else:
        finalized_table = overview_table_expanded

    # Every overview column is present, also when a measurement was left blank
    overview_columns = membrane_overview_columns + (ap1_overview_columns if include_fp else [])
    finalized_table = finalized_table.reindex(columns = overview_columns)

    return finalized_table, notes

#! ----- Util functions

def unlist_arrays_in_all_cells(table: pd.DataFrame):
    """
    Go through each column, and apply function to each cell.
    If the value is in an numpy array, select the first element in the array.
    Otherwise, keep the cell value as is
    """
    for col in table.columns.values:
        table[col] = table[col].apply(lambda x: x[0] if isinstance(x, np.ndarray) else x)
    return table


def remove_inf_all_cells(table: pd.DataFrame):
    """
    Go through each column, and apply function to each cell.
    Replaces Inf with None
    """
    for col in table.columns.values:
        table[col] = table[col].apply(lambda x: None if np.isinf(x) else x)
    return table


#! ----- Create Complete Table functions

def create_ap_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    """ Error Checks:
    - generate_ipfx_table - checks recording and protocol sweep
    - (verify_ipfx_table and verify_ap_table) which checks if the tables are empty - indicating no sweeps
    """
    
    # Generate tables
    ipfx_table = generate_ipfx_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
    ap_table =  generate_AP_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
        
    # Verify both tables to make sure there not empty
    # Both are verified for channels within the prior step
    verify_no_firing_sweeps(ipfx_table)
    verify_no_firing_sweeps(ap_table)

    final_ap_table = merge_ipfx_ap_tables(ipfx_table, ap_table)
    # Unlist the elements in lists
    complete_ap_table = unlist_arrays_in_all_cells(final_ap_table)

    return complete_ap_table

def create_membrane_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    """ Error Checks:
    Raises error - generate_membrane_potential_table - checks recording and protocol sweep, and checks for
    NoNegativeSweepsError  
    """

    # Generate tables
    table_membrane_properties = generate_membrane_potential_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end)
    
    # Unlist the elements in lists
    complete_membrane_properties_withtout_lists = unlist_arrays_in_all_cells(table_membrane_properties)
    complete_membrane_properties = remove_inf_all_cells(complete_membrane_properties_withtout_lists)

    return complete_membrane_properties

def create_neuronal_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp):
    """Error Checks:
        - Raises Warning -  if a cell is missing sweps with action potential
        - Raises Error - generate_neuronal_overview_table (inside both get_slope_for_input_reistance and initialize_overview_table) -
             checks recording and protocol sweep, and checks for NoNegativeSweepsError
    """
        
    # Generate tables
    neuronal_overview_table, notes = generate_neuronal_overview_table(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp)  
    # Unlist the elements in lists
    complete_neuronal_overview_table = unlist_arrays_in_all_cells(neuronal_overview_table)

    # notes: measurements left blank or calculated another way
    return complete_neuronal_overview_table, notes

#! ----- Neuronal overview Table for neurons recorded across several files
# Same eFEL features and rules as the single-file overview above, so a neuron recorded in a single file
# gets exactly the same values

overview_features = ['voltage', 'steady_state_voltage_stimend', 
                     'current', 'time_constant', 'voltage_base',
                     'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                     'sag_ratio2', 'AP_amplitude']

ap1_features = ['voltage', 'steady_state_voltage_stimend', 
                'current', 'time_constant', 'voltage_base',
                'sag_amplitude', 'sag_time_constant', 'decay_time_constant_after_stim',
                'sag_ratio2', 'AP_amplitude', 'peak_voltage', 'AP_width', 'AP_duration_half_width',
                'spike_half_width', 'AP_fall_time',
                'AP_begin_voltage', 'AP_peak_upstroke', 'AP_peak_downstroke',
                'AP_rise_rate', 'AP_begin_indices','AHP_time_from_peak',
                'AP_fall_rate','AP_rise_time','AP_phaseslope','AHP_depth_abs',
                'AHP_depth','AP_duration_half_width', 
                'Spikecount', 'AHP_depth_abs_slow',
                'time_to_first_spike', 'AP2_AP1_diff', 'AP2_AP1_peak_diff', 'min_AHP_values', 
                'min_voltage_between_spikes', 'mean_frequency', 'mean_AP_amplitude', 
                'peak_indices']

ap1_columns = ['Rheobase (pA)', 'AP1 Latency (ms)', 'AP1 amplitude (mV)', 'AP1 peak (mV)', 'AP1 width (ms)',
               'AP1 half width (ms)', 'AP1 threshold (mV)', 'AP1 peak upstroke (V/s)', 'AP1 peak downstroke (V/s)',
               'AP1 rise rate', 'AP1 fall rate', 'AP1 rise time (ms)', 'AP1 fall time (ms)', 'AHP1 abs depth',
               'AHP1 time from peak (ms)', 'AHP1 depth from threshold (mV)']


def has_no_action_potentials(feature_values):
    return feature_values['AP_amplitude'] is None or len(feature_values['AP_amplitude']) < 1


def collect_recording_sweeps(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    """
    Current and features of every sweep of one recording, for a neuron combined from several files.
    Raises the same channel errors as the other tables. Negative sweeps are checked per neuron instead,
    because one of a neuron's files may contain only depolarizing steps.
    """
    sweeps = []
    for_verification_all_currents = []
    for_verification_all_voltages = []

    t1 = int(t1_c*abf.dataPointsPerMs) 
    t2 = int(t2_c*abf.dataPointsPerMs)

    for sweep in abf.sweepList:
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)
        # Defines a trace and region of analysis
        trace = {'T': abf.sweepX*1000, #convert to ms
                'V': abf.sweepY,
                'I': abf_c.sweepC,
                'stim_start' : [stim_start],
                'stim_end' : [stim_end]}

        # For verification of channels
        for_verification_all_currents.extend(abf_c.sweepC)
        for_verification_all_voltages.append(abf.sweepY)

        feature_values = getFeatureValues([trace], overview_features, raise_warnings=None)[0]
        sweeps.append({'sweep': sweep,
                       'current': np.average(abf_c.sweepC[t1:t2]),
                       'features': feature_values})

    verify_protocol_channel(for_verification_all_currents)
    verify_recording_channel(for_verification_all_voltages)

    return {'sweeps': sweeps,
            'has_negative_current': bool(np.any(np.array(for_verification_all_currents) < 0))}


def are_there_spikes(abf, abf_c, stim_start, stim_end):
    """ This function tests for sweeps with action potentials"""
    sfx = SpikeFeatureExtractor(start=(stim_start/1000), end=(stim_end/1000), filter=None)
    sfx_results = sfx.process(abf.sweepX, abf.sweepY, abf_c.sweepC)

    stfx = SpikeTrainFeatureExtractor (start=(stim_start/1000), end=(stim_end/1000))
    stfx_results = stfx.process(abf.sweepX, abf.sweepY, abf_c.sweepC, sfx_results)

    return stfx_results['avg_rate'] > 0


def get_ap1_data(abf, abf_c, channel, channel_c, t1_c, t2_c, stim_start, stim_end):
    """
    Rheobase and first action potential of one recording, with the same rule as the single-file overview:
    the sweep with the lowest positive (or zero) current step that has action potentials.
    Returns None if the recording has no such sweep.
    """
    ap1_data = None
    t1 = int(t1_c*abf.dataPointsPerMs) 
    t2 = int(t2_c*abf.dataPointsPerMs)

    for sweep in abf.sweepList:
        abf.setSweep(sweep, channel = channel)
        abf_c.setSweep(sweep, channel = channel_c)
        # Defines a trace and region of analysis
        trace = {'T': abf.sweepX*1000, #convert to ms
                'V': abf.sweepY,
                'I': abf_c.sweepC,
                'stim_start' : [stim_start],
                'stim_end' : [stim_end]}
        current_mean = np.average(abf_c.sweepC[t1:t2])

        # A sweep with the same or a higher current can't lower the rheobase (protocols may run from high to low currents)
        if ap1_data is not None and current_mean >= ap1_data['Rheobase (pA)']:
            continue

        feature_values = getFeatureValues([trace], ap1_features, raise_warnings=None)[0]

        if feature_values['AP_amplitude'] is not None:
            if len(feature_values['AP_amplitude']) > 0 and current_mean >= 0:
                if are_there_spikes(abf, abf_c, stim_start, stim_end):
                    ap1_data = {'Rheobase (pA)': current_mean,
                                'AP1 Latency (ms)': feature_values['time_to_first_spike'][0],
                                'AP1 amplitude (mV)': list(feature_values['AP_amplitude'])[0],
                                'AP1 peak (mV)': feature_values['peak_voltage'][0],
                                'AP1 width (ms)': feature_values['AP_width'][0],
                                'AP1 half width (ms)': feature_values['spike_half_width'][0],
                                'AP1 threshold (mV)': feature_values['AP_begin_voltage'][0],
                                'AP1 peak upstroke (V/s)': feature_values['AP_peak_upstroke'][0],
                                'AP1 peak downstroke (V/s)': feature_values['AP_peak_downstroke'][0],
                                'AP1 rise rate': feature_values['AP_rise_rate'][0],
                                'AP1 fall rate': feature_values['AP_fall_rate'][0],
                                'AP1 rise time (ms)': feature_values['AP_rise_time'][0],
                                'AP1 fall time (ms)': feature_values['AP_fall_time'][0],
                                'AHP1 abs depth': feature_values['AHP_depth_abs'][0],
                                'AHP1 time from peak (ms)': feature_values['AHP_time_from_peak'][0],
                                'AHP1 depth from threshold (mV)': (feature_values['AHP_depth_abs'][0] - feature_values['AP_begin_voltage'][0])}
    return ap1_data


def create_grouped_neuronal_overview_table(recordings, channel, channel_c, t1_c, t2_c, stim_start, stim_end, include_fp):
    """
    One neuronal overview row for a neuron recorded across several files.
    recordings: list of {'file', 'abf', 'abf_c', 'sweeps', 'has_negative_current'} (see collect_recording_sweeps),
                in file order - the first file is used where a single value is needed
    - Resting membrane potential: first sweep of the first file
    - Sag amplitude and Sag ratio: sweep with the lowest injected current over all files (ties: first file)
    - Input resistance: one regression of the voltage change (steady state - baseline of the same sweep) on the
      current, pooling the negative, AP-free sweeps of all files (dV/I if there is only one negative current)
    - Membrane time constant: -50 to -40 pA sweeps of all files, with fallbacks (overview_time_constant)
    - Rheobase and AP1 data: lowest current with action potentials over all files (ties: first file)
    A measurement that fails is left blank and noted; the rest of the row is still added.
    Returns the table, the input resistance regression (for the combined plot, None if it failed) and the notes
    """
    table = pd.DataFrame(index = [0])
    # Measurements left blank or calculated another way - shown in the log and the status window
    notes = []

    def leave_blank(columns, measurement, e):
        """One measurement failed: leave its cells blank and note why. Wrong channels or protocol times are re-raised"""
        if is_settings_error(e):
            raise e
        for column in columns:
            table.loc[0, column] = None
        note = f"{measurement} left blank ({describe_failure(e)})"
        logging.warning(f"--> {note}")
        notes.append(note)

    # Resting membrane potential is taken from the first sweep of the first file
    try:
        table.loc[0, 'Resting membrane potential (mV)'] = recordings[0]['sweeps'][0]['features']['voltage_base'][0]
    except Exception as e:
        leave_blank(['Resting membrane potential (mV)'], "Resting membrane potential", e)

    # SAG is measured on the most hyperpolarized sweep over all files, i.e. the lowest injected current
    try:
        sag_file = recordings[0]['file']
        sag_sweep = recordings[0]['sweeps'][0]
        for recording in recordings:
            for sweep in recording['sweeps']:
                if sweep['current'] < sag_sweep['current']:
                    sag_file, sag_sweep = recording['file'], sweep
        logging.info(f"--> Sag measured on {sag_file}, sweep {sag_sweep['sweep']} ({sag_sweep['current']:.0f} pA)")

        sag_feature_values = sag_sweep['features']
        table.loc[0, 'Sag amplitude (mV)'] = sag_feature_values['sag_amplitude']
        table.loc[0, 'Sag ratio'] = sag_feature_values['sag_ratio2'] if sag_feature_values['sag_amplitude'] is not None else None
    except Exception as e:
        leave_blank(['Sag amplitude (mV)', 'Sag ratio'], "Sag amplitude and sag ratio", e)

    # Input resistance - one regression of the voltage change (steady state - baseline of the same sweep) on the current,
    # pooling the hyperpolarizing (negative current) sweeps without action potentials of all files
    regression = None
    slope_of_input_resistance = None
    try:
        points_by_file = {}
        for recording in recordings:
            currents, delta_vs = [], []
            for sweep in recording['sweeps']:
                if has_no_action_potentials(sweep['features']) and sweep['current'] < 0:
                    currents.append(sweep['current'])
                    delta_vs.append(sweep['features']['steady_state_voltage_stimend'][0] - sweep['features']['voltage_base'][0])
            points_by_file[recording['file']] = (currents, delta_vs)
        all_currents = [current for currents, _ in points_by_file.values() for current in currents]
        all_delta_vs = [delta_v for _, delta_vs in points_by_file.values() for delta_v in delta_vs]
        slope_of_input_resistance, intercept = input_resistance_regression(all_currents, all_delta_vs)
        if len(set(all_currents)) < 2:
            logging.info(f"--> Only one negative current step ({all_currents[0]:.0f} pA) - input resistance is dV/I")
        table.loc[0, 'Membrane Input Restance (GOhm)'] = slope_of_input_resistance
        regression = {'points_by_file': points_by_file, 'slope': slope_of_input_resistance, 'intercept': intercept}
    except Exception as e:
        slope_of_input_resistance = None
        leave_blank(['Membrane Input Restance (GOhm)'], "Input resistance", e)

    # Membrane time constant - sweeps with -50 <= current <= -40 of all files, with fallbacks
    try:
        membrane_time_constant, option, description = overview_time_constant([(recording['file'], recording['abf'], recording['abf_c']) for recording in recordings],
                                                                             channel, channel_c, t1_c, t2_c, stim_start, stim_end)
    except Exception as e:
        if is_settings_error(e):
            raise
        membrane_time_constant, option, description = None, 5, f"option 5 of 5 - left blank ({describe_failure(e)})"
    logging.info(f"--> Membrane time constant: {description}")
    if option > 1:
        notes.append(f"Membrane time constant: {description}")
    table.loc[0, 'Membrane time constant (ms)'] = membrane_time_constant

    if membrane_time_constant is not None and slope_of_input_resistance is not None:
        table.loc[0, 'Membrane capacitance (pF)'] = membrane_time_constant/slope_of_input_resistance
    else:
        table.loc[0, 'Membrane capacitance (pF)'] = None
        if membrane_time_constant is not None:
            notes.append("Membrane capacitance left blank (no input resistance)")
            logging.warning("--> Membrane capacitance left blank (no input resistance)")

    # Rheobase and AP1 data from the file with the lowest rheobase
    if include_fp:
        rheobase_file, ap1_data = None, None
        for recording in recordings:
            try:
                recording_ap1_data = get_ap1_data(recording['abf'], recording['abf_c'], channel, channel_c, t1_c, t2_c, stim_start, stim_end)
            except Exception as e:
                if is_settings_error(e):
                    raise
                note = f"Rheobase and AP1 values: {recording['file'][:-4]} left out ({describe_failure(e)})"
                logging.warning(f"--> {note}")
                notes.append(note)
                continue
            if recording_ap1_data is not None and (ap1_data is None or recording_ap1_data['Rheobase (pA)'] < ap1_data['Rheobase (pA)']):
                rheobase_file, ap1_data = recording['file'], recording_ap1_data

        for column in ap1_columns:
            table.loc[0, column] = ap1_data[column] if ap1_data is not None else None

        if ap1_data is None:
            logging.warning(f"--> There were no sweeps with action potentials")
            notes.append("Rheobase and AP1 values left blank (no sweep with action potentials)")
        else:
            logging.info(f"--> Rheobase and AP1 data from {rheobase_file}")

    # Every overview column is present, also when a measurement was left blank
    table = table.reindex(columns = membrane_overview_columns + (ap1_overview_columns if include_fp else []))

    return unlist_arrays_in_all_cells(table), regression, notes
