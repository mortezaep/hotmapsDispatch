# -*- coding: utf-8 -*-
"""
Copyright © 2021, jh

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.


module name:  readWriteDatFiles.py
Created on:   2021-03-22
@author:      jh

This script is for reading and writing dat files
"""
# =============================================================================
# needed modules
# =============================================================================
from pathlib import Path
from pprint import pprint
import pandas as pd
import numpy as np
import pickle
import os

# =============================================================================
# global paths and variables
# =============================================================================
BASE_DIR = Path(__file__).parent.resolve()

# =============================================================================
# functions and classes
# =============================================================================
def opendat(string,path2dat = BASE_DIR):
    profile_path = path2dat.joinpath(f"{string}_profiles.dat")
    with open(profile_path,"rb") as file:
        profile = pickle.load(file)

    mapper_path = path2dat.joinpath(f"{string}_name_map.dat")
    with open(mapper_path,"rb") as file:
        mapper = pickle.load(file)

    return profile, mapper
# =============================================================================
def savedat(profile, mapper, string, path2dat = BASE_DIR):
    profile_path = path2dat.joinpath(f"{string}_profiles.dat")
    with open(profile_path,"wb") as file:
        pickle.dump(profile,file)

    mapper_path = path2dat.joinpath(f"{string}_name_map.dat")
    with open(mapper_path,"wb") as file:
        pickle.dump(mapper,file)
# =============================================================================

def empty_dats(BASE_DIR):
    for fp in BASE_DIR.glob("*profiles.dat"):
        with open(fp,"wb") as f:
            pickle.dump({('default', 2016):np.ones(8760)*1e-3},f)
    for fp in BASE_DIR.glob("*map.dat"):
        with open(fp,"wb") as f:
            pickle.dump(dict(default="Wien"),f)
    return None
# =============================================================================
    
def add_profile(short,name,year,profile,string,new=True):
    """This function adds a numpy array into the dat files

    Args:
        short (str): short hand name of the profile
        name (str): long name of the profile
        year (int): year of the profile
        profile (numpy.array): (8760,) vector   
        string (str): name of the dat file 
                      options available:
                        "inlet_temperature",
                        "load",
                        "price",
                        "radiation",
                        "return_temperature",
                        "river_temperature",
                        "temperature",
                        "wastewater_temperature"
        new (bool, optional): flag to create a new dat file or to add . 
                              Defaults to True (creates a new dat file with the profile).

    Returns:
        (bool): True if it succeed and False if it failed to add the profile
    """

    dat_files = ["inlet_temperature","load","price","radiation", "return_temperature",
                 "river_temperature","temperature","wastewater_temperature", "excessheat_temperature"]
    if string not in dat_files:
        print(f"{string} is not a valid dat file, select one of {dat_files}")
        return False
    if len(profile) != 8760:
        print(f"The profile you want to add is not 8760 long but {len(profile)} ")
        return False
    m = {short:name}
    p = {(short,int(year)):profile}
    if new:
        p2,m2 = {('default', 2016):np.ones(8760)*1e-3},dict(default="Wien")
    else:
        p2,m2 = opendat(string)
    m = {**m2,**m}
    # print(m)
    p = {**p2,**p}
    savedat(p,m,string)
    return True


def main(arg,*args,**kwargs):
    print(arg)
    return None

# =============================================================================
# main function
# =============================================================================
if __name__ == "__main__":
    # empty_dats(BASE_DIR)  # empty all dat files 
    manual_file_path  = r"C:\Users\Nirav\OneDrive - TU Wien\Desktop\PED_SupplyOptimization\hotmapsDispatch\app\modules\common\AD\F16_input"
    BASE_DIR = Path(manual_file_path).resolve()

    df = pd.read_excel(r"C:\Users\Nirav\OneDrive - TU Wien\Desktop\Projects\PEDVolution\PED site Details\Kranj\SLO PED- PlaninKranj urni podatki 2024.xlsx")

    add_profile(short="kranj",
            name="Kranj - Slovenia",
            year=2024,
            profile= list(df.temperature[0:8760]),
            string="temperature",
            new=False)

    temperature_profile, temperature_mapper = opendat("temperature", BASE_DIR)

    add_profile(short="kranj",
            name="Kranj - Slovenia",
            year=2024,
            profile= list(df.supply[0:8760]),
            string="inlet_temperature",
            new=False)
    inlet_profile, inlet_mapper = opendat("inlet_temperature", BASE_DIR)


    # sale_elec_price = elec_price + 50
    add_profile(short="kranj",
            name="Kranj - Slovenia",
            year=2024,
            profile= list(df.price[0:8760]),
            string="price",
            new=False)

    price_profile, price_mapper = opendat("price", BASE_DIR)

    add_profile(short="kranj",
            name="Kranj - Slovenia",
            year=2024,
            profile= list(df.demand[0:8760]),
            string="load",
            new=False)

    demand_profile, demand_mapper = opendat("load", BASE_DIR)

    add_profile(short="kranj",
            name="Kranj - Slovenia",
            year=2024,
            profile= list(df.returntemp[0:8760]),
            string="return_temperature",
            new=False)

    return_profile, return_mapper = opendat("return_temperature", BASE_DIR)

    # ##### Add new dat file for waste heat #####
    # add_profile(short="kranj",
    #         name="Kranj - Slovenia",
    #         year=2024,
    #         profile= list(df.wasteheat[0:8760]),
    #         string="excessheat_temperature",
    #         new=True)
    
    # wasteheat_profile, wasteheat_mapper = opendat("excessheat_temperature", BASE_DIR)
    
    
    
                


# =============================================================================
