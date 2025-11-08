#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Headless runner for HotMaps Dispatch application.
This script loads an Excel file, runs the model, and saves outputs automatically.
"""
import os
import sys
import time
import pandas as pd
import numpy as np
import json
from zipfile import ZipFile
import datetime
from pathlib import Path

# Make sure the application directories are in the path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# Import required modules from the main app
from AD.F16_input.main import extract, find_FiT
import CM.CM_TUWdispatch.run_cm as dispatch
from CM.CM_TUWdispatch.plot_bokeh import plot_solutions
from CM.CM_TUWdispatch.save_sol_to_json import json2xlsx
from bokeh.plotting import output_file, save
from bokeh.models.widgets import Tabs

# Define paths similar to the main app
path = parent_dir
path_parameter = os.path.join(path, "AD", "F16_input", "DH_technology_cost.xlsx")
path2data = os.path.join(path, "AD", "F16_input")

def load_extern_data(name):
    """Load external data from pickle files"""
    with open(os.path.join(path2data, name + "_name_map.dat"), "rb") as file:
        dict_map = pickle.load(file)
    dict_map_inv = {v: k for k, v in dict_map.items()}
    with open(os.path.join(path2data, name + "_profiles.dat"), "rb") as file:
        dic = pickle.load(file)
    return dict_map, dict_map_inv, dic

def run_headless(input_file, output_dir):
    """Run the model with the specified input file and save outputs to the output directory"""
    print(f"Starting headless run with input: {input_file}")
    print(f"Outputs will be saved to: {output_dir}")
    
    # Create output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Step 1: Load input data
    print("Loading input data...")
    
    # Load external data files
    price_name_map, price_name_map_inv, prices = load_extern_data("price")
    load_name_map, load_name_map_inv, load_profiles = load_extern_data("load")
    radiation_name_map, radiation_name_map_inv, radiation = load_extern_data("radiation")
    temperature_name_map, temperature_name_map_inv, temperature = load_extern_data("temperature")
    river_temperature_name_map, river_temperature_name_map_inv, river_temperature = load_extern_data("river_temperature")
    wastewater_temperature_name_map, wastewater_temperature_name_map_inv, wastewater_temperature = load_extern_data("wastewater_temperature")
    inlet_temperature_name_map, inlet_temperature_name_map_inv, inlet_temperature = load_extern_data("inlet_temperature")
    return_temperature_name_map, return_temperature_name_map_inv, return_temperature = load_extern_data("return_temperature")
    
    # Define model and widget key mappings
    widgets_keys = ["Radiation", "Temperature", "Electricity price", "Sale Electricity price", 
                    "Heat Demand", "Inlet Temperature", "Return Temperature", 
                    "River Temperature", "Waste Water Temperature"]
    model_keys = ["radiation", "temp", "electricity", "sale_electricity", "demand_th",
                  "inlet_temp", "return_temp", "river_temp", "wastewater_temp"]
    widget_to_model_keys_dict = dict(zip(widgets_keys, model_keys))
    
    # Load Excel file
    sheets = ['Heat Generators', 'prices and emmision factors', 
              'financal and other parameteres', "Heat Storage", "Techologies"]
    excel_object = pd.ExcelFile(input_file)
    
    # Step 2: Process data
    print("Processing data...")
    
    # Process heat generators
    data = excel_object.parse(sheet_name=sheets[0], index_col=0)
    heat_generators = data[input_list].apply(pd.to_numeric, errors='ignore').fillna(0)
    
    # Process prices
    prices_data = excel_object.parse(sheet_name=sheets[1], index_col=0).apply(pd.to_numeric, errors='ignore').fillna(0)
    
    # Process general data
    general_data = excel_object.parse(sheet_name='Data', index_col=0).apply(pd.to_numeric, errors='ignore').fillna(0)
    
    # Process heat storage data
    heat_storage_data = excel_object.parse(sheet_name=sheets[3]).apply(pd.to_numeric, errors='ignore').fillna(0).reset_index()
    
    # Process energy carrier data
    carrier_data = excel_object.parse(sheet_name='Energy Carrier', index_col=0)
    carrier_data = carrier_data.set_index(carrier_data["name"])
    del carrier_data["name"]
    carrier_dict = carrier_data.to_dict()["carrier"]
    
    # Step 3: Set up the model input
    print("Setting up model input...")
    
    # Create the data structure required by the dispatch model
    model_data = {}
    model_data["energy_carrier_prices"] = {}
    model_data["energy_carrier"] = {}
    model_data["threshold_heatpump"] = -20
    
    # Add heat generators
    heat_generators_dict = heat_generators.set_index("name").to_dict()
    for key in heat_generators_dict:
        model_data[input_list_mapper[key]] = heat_generators_dict[key]
    
    # Add prices
    prices_dict = prices_data.set_index(input_price_list[0]).to_dict()
    for key in prices_dict:
        model_data[input_price_list_mapper[key]] = prices_dict[key]
    
    # Add parameters
    model_data["P_co2"] = float(general_data[parameter_list[0]].values[0])
    model_data["interest_rate"] = float(general_data[parameter_list[1]].values[0])
    model_data["toatl_RF"] = float(general_data[parameter_list[2]].values[0])
    model_data["total_demand"] = float(general_data[parameter_list[3]].values[0])
    
    # Add profiles (scaled by 3.0 for electricity prices)
    for wk, mk in widget_to_model_keys_dict.items():
        if wk in ["Electricity price", "Sale Electricity price"]:
            # Apply scaling of 3.0 for electricity prices
            if mk == "electricity":
                profile = dict(zip(range(1, 8761), [x * 3.0 for x in prices[price_name_map_inv["Wien"], 2016]]))
                model_data["energy_carrier_prices"][mk] = profile
            else:
                profile = dict(zip(range(1, 8761), [x * 3.0 for x in prices[price_name_map_inv["Wien"], 2016]]))
                model_data[mk] = profile
        else:
            # Use default profiles for other data
            if wk == "Heat Demand":
                demand_profile = load_profiles[load_name_map_inv["Wien"], 2016]
                model_data[mk] = dict(zip(range(1, 8761), demand_profile))
            elif wk == "Temperature":
                temp_profile = temperature[temperature_name_map_inv["Wien"], 2016]
                model_data[mk] = dict(zip(range(1, 8761), temp_profile))
            else:
                # Use default values for other profiles
                profile = []
                if wk == "Radiation":
                    profile = radiation[radiation_name_map_inv["Wien"], 2016]
                elif wk == "Inlet Temperature":
                    profile = inlet_temperature[inlet_temperature_name_map_inv["Wien"], 2016]
                elif wk == "Return Temperature":
                    profile = return_temperature[return_temperature_name_map_inv["Wien"], 2016]
                elif wk == "River Temperature":
                    profile = river_temperature[river_temperature_name_map_inv["Wien"], 2016]
                elif wk == "Waste Water Temperature":
                    profile = wastewater_temperature[wastewater_temperature_name_map_inv["Wien"], 2016]
                
                model_data[mk] = dict(zip(range(1, 8761), profile))
    
    # Add heat storage
    heat_storage_dict = heat_storage_data.set_index("name").to_dict()
    for key in heat_storage_dict:
        model_data[heat_storage_list_mapper[key]] = heat_storage_dict[key]
    
    # Add technologies
    model_data["tec_hs"] = list(heat_storage_data["name"].values)
    model_data["tec"] = list(heat_generators["name"].values)
    model_data["all_heat_geneartors"] = model_data["tec"] + model_data["tec_hs"]
    
    # Add energy carriers
    model_data["energy_carrier"] = carrier_dict
    
    # Step 4: Run the model
    print("Running dispatch model...")
    
    # Set investment mode (all rows selected)
    inv_flag = True
    selection = [list(range(len(heat_generators))), list(range(len(heat_storage_data)))]
    
    # Run the dispatch model
    solutions, message, _ = dispatch.main(model_data, inv_flag, selection)
    
    if isinstance(solutions, str) and solutions.startswith("Error"):
        print(f"Error running model: {message}")
        return False
    
    # Step 5: Save results
    print("Saving results...")
    time_id = datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")
    output_folder = os.path.join(output_dir, time_id)
    os.makedirs(output_folder, exist_ok=True)
    
    # Create HTML output
    output_tabs = plot_solutions(solution=solutions)
    if output_tabs == "Error4":
        print("Error generating plots")
    else:
        # Save HTML
        filename = "output_graphs.html"
        path_download_html = os.path.join(output_folder, filename)
        output_file(path_download_html, title="Dispatch output", mode='inline')
        save(Tabs(tabs=output_tabs))
        print(f"Saved HTML to: {path_download_html}")
        
        # Save JSON
        filename = "output_data.json"
        path_download_json = os.path.join(output_folder, filename)
        with open(path_download_json, "w") as f:
            json.dump(solutions, f)
        print(f"Saved JSON to: {path_download_json}")
        
        # Save Excel
        filename = "output_data.xlsx"
        path_download_xlsx = os.path.join(output_folder, filename)
        json2xlsx(solutions, path_download_xlsx, tidy=True)
        print(f"Saved Excel to: {path_download_xlsx}")
        
        # Create ZIP file with all outputs
        filename = "output_data.zip"
        path_download_zip = os.path.join(output_folder, filename)
        with ZipFile(path_download_zip, "w") as zip_file:
            for file in [path_download_html, path_download_json, path_download_xlsx]:
                zip_file.write(file, os.path.basename(file))
        print(f"Saved ZIP to: {path_download_zip}")
    
    print(f"All outputs saved to: {output_folder}")
    return True

if __name__ == "__main__":
    import argparse
    import pickle
    
    parser = argparse.ArgumentParser(description='Run the HotMaps Dispatch Model in headless mode')
    parser.add_argument('--input', type=str, required=True, help="input Excel file path")
    parser.add_argument('--output', type=str, required=True, help="output directory to save results")
    parser.add_argument('--solver', type=str, default="gurobi", help="solver to use (gurobi, glpk, etc)")
    args = parser.parse_args()
    
    # Input and output variable lists - these need to match the main application
    input_list = ['name', 'installed capacity (MW_th)', 'efficiency th', 'efficiency el',
              'investment costs (EUR/MW_th)', 'OPEX fix (EUR/MWa)', 'OPEX var (EUR/MWh)',
              'Coldstart Costs (EUR/Start)', 'life time', 'renewable factor', 'must run [0-1]',
              "Maximal Available Potential [MWh]", "Maximal Output Power [MW]",
              "Excess Heat Source Price [EUR/MWh]", "Ramping Costs [EUR/MWh]", "type"]
    
    input_price_list = ["energy carrier", "prices(EUR/MWh)", "emission factor [tCO2/MWh]"]
    parameter_list = ['CO2 Price [EUR/tC02]', 'Interest Rate [0-1]', 
                      'Minimum Renewable Factor [0-1]', 'Total Demand[ MWh]']
    
    # Load mappers
    input_list_mapper = pd.read_excel(path_parameter)[0:1].iloc[0].to_dict()
    input_price_list_mapper = pd.read_excel(path_parameter, 'prices and emmision factors')[0:1].iloc[0].to_dict()
    parameter_list_mapper = pd.read_excel(path_parameter, 'financal and other parameteres')[0:1].iloc[0].to_dict()
    heat_storage_list_mapper = pd.read_excel(path_parameter, 'Heat Storage')[0:1].iloc[0].to_dict()
    
    # Run headless
    run_headless(args.input, args.output)