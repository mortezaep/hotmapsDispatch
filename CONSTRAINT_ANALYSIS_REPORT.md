# Constraint Functions Analysis Report
## HotMaps Dispatch Model - simpel_dispatch.py

**Generated:** Analysis of all constraint functions in the district heating optimization model

**Model Type:** Mixed-Integer Linear Programming (MILP) for district heating system dispatch and capacity planning

**Optimization Framework:** Pyomo with Gurobi solver

---

## Table of Contents
1. [Energy Balance Constraints](#1-energy-balance-constraints)
2. [Capacity Constraints](#2-capacity-constraints)
3. [Technology-Specific Operational Constraints](#3-technology-specific-operational-constraints)
4. [Storage Constraints](#4-storage-constraints)
5. [Operational Cost Constraints](#5-operational-cost-constraints)
6. [Policy & Environmental Constraints](#6-policy--environmental-constraints)

---

## 1. Energy Balance Constraints

### 1.1 **Generation Covers Demand** (Lines 160-164)
**Constraint Name:** `genearation_covers_demand_t`

**Mathematical Formulation:**
```
Σⱼ x_th_jt[j,t] - Σ_hs x_load_hs_t[hs,t] = demand_f × demand_th_t[t]
         ∀t ∈ {1,...,8760}
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `x_load_hs_t`: Net storage flow for heat storage hs at time t [MW_th] (positive=charging, negative=discharging)
- `demand_f`: Demand scaling factor [dimensionless]
- `demand_th_t`: Hourly thermal demand at time t [MW_th]

**Physical Meaning:**
- **Primary energy balance constraint** ensuring heat supply meets demand at every hour
- Left side: total thermal generation minus net storage charging (discharge when positive)
- Right side: scaled hourly demand (scaling allows load expansion/investment scenarios)
- Storage handles arbitrage: positive `x_load_hs_t` reduces supply; negative increases it
- Critical for feasibility; violations indicate insufficient capacity

**Implementation Notes:**
- `demand_f` enables scenario analysis (e.g., 1.0 = base, 1.2 = 20% growth)
- Storage is modeled via a single signed variable; positive = charge, negative = discharge

---

## 2. Capacity Constraints

### 2.1 **Potential Resource Restriction** (Lines 133-139)
**Constraint Name:** `potential_restriction_rule`

**Mathematical Formulation:**
```
Σₜ x_th_jt[j,t] ≤ potential_j[j]     ∀j where potential_j[j] > 0
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `potential_j`: Maximum annual energy potential for generator j [MWh/yr]

**Physical Meaning:**
- Limits annual energy extraction for constrained resources (e.g., geothermal, renewable)
- Applies when a maximum annual MWh exists
- Without a cap (e.g., gas) this constraint is skipped
- Resource type examples: geothermal heat, biomass availability, site-specific renewable limits

**Implementation Notes:**
- Conditional: only active if `potential_j[j] > 0`
- Prevents over-exploitation over the year

---

### 2.2 **Power Capacity Restriction** (Lines 141-147)
**Constraint Name:** `power_restriction_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≤ pow_cap_j[j]     ∀j,t where pow_cap_j[j] > 0
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `pow_cap_j`: Pre-existing static power capacity limit for generator j [MW_th]

**Physical Meaning:**
- Caps hourly thermal output by pre-existing static power capacity
- Independent of installed `Cap_j`; applies to existing systems
- Used for legacy constraints or permitting limits
- Skip when no fixed cap

**Implementation Notes:**
- Hourly per technology; different from installable capacity

---

### 2.3 **Maximum Installation Capacity** (Lines 167-174)
**Constraint Name:** `capacity_restriction_max_j`

**Mathematical Formulation:**
```
If inv_flag = True:
    Cap_j[j] ≤ demand_f × max_demad     ∀j
If inv_flag = False:
    Cap_j[j] = x_th_cap_j[j]            ∀j
```
Where:
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `demand_f`: Demand scaling factor [dimensionless]
- `max_demad`: Maximum hourly demand over the year [MW_th]
- `x_th_cap_j`: Pre-installed thermal capacity for generator j [MW_th]

**Physical Meaning:**
- **Investment mode**: caps additions to peak demand
- **Dispatch mode**: fixes installed capacity
- `max_demad` is annual maximum demand
- Prevents oversized assets

**Implementation Notes:**
- `inv_flag` switches between dispatch-only and capacity planning

---

### 2.4 **Minimum Installation Capacity** (Lines 176-178)
**Constraint Name:** `capacity_restriction_min_j`

**Mathematical Formulation:**
```
Cap_j[j] ≥ x_th_cap_j[j]     ∀j
```
Where:
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `x_th_cap_j`: Pre-installed thermal capacity for generator j [MW_th]

**Physical Meaning:**
- Lower bound: cannot decommission existing capacity
- Returns at installed if in dispatch mode (`inv_flag = False`)
- Allows expansion in investment mode

---

### 2.5 **Generation Below Installed Capacity** (Lines 181-184)
**Constraint Name:** `generation_restriction_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≤ (Cap_j[j] / n_th_nom_jt[j,t]) × n_th_jt[j,t] × Active_jt[j,t] × restriction_factor_jt[j,t]
                                    ∀j,t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `n_th_nom_jt`: Nominal thermal efficiency at standard conditions for generator j at time t [dimensionless]
- `n_th_jt`: Actual thermal efficiency for generator j at time t [dimensionless]
- `Active_jt`: Binary variable indicating if generator j is active/on at time t [0 or 1]
- `restriction_factor_jt`: Availability/restriction factor for generator j at time t [0-1]

**Physical Meaning:**
- Actual dispatch ≤ available capacity adjusted for weather/maintenance and commitment
- `n_th_nom_jt`, `n_th_jt` normalize to installed capacity and derate; `Active_jt` turns unit on/off; `restriction_factor_jt` reflects availability

**Implementation Notes:**
- Non-linear in theory, linearized with binary `Active_jt`; `restriction_factor_jt` from preprocessing (weather/limits)

---

### 2.6 **Generation Minimum Operating Power** (Lines 187-190)
**Constraint Name:** `generation_minimum_hp_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≥ (Cap_j[j] / n_th_nom_jt[j,t]) × n_th_jt[j,t] × Active_jt[j,t] × min_out_factor_j[j]
                                    ∀j,t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `n_th_nom_jt`: Nominal thermal efficiency at standard conditions for generator j at time t [dimensionless]
- `n_th_jt`: Actual thermal efficiency for generator j at time t [dimensionless]
- `Active_jt`: Binary variable indicating if generator j is active/on at time t [0 or 1]
- `min_out_factor_j`: Minimum output factor as fraction of capacity for generator j [dimensionless]

**Physical Meaning:**
- When on, output must exceed minimum part-load; off when `Active_jt = 0`
- Combines technical minimum and commitment

---

### 2.7 **Must-Run Constraint** (Lines 193-196)
**Constraint Name:** `must_run_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≥ mr_j[j] × Cap_j[j] / n_th_nom_jt[j,t] × n_th_jt[j,t] × restriction_factor_jt[j,t]
                                    ∀j,t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `mr_j`: Must-run fraction of capacity for generator j [dimensionless, 0-1]
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `n_th_nom_jt`: Nominal thermal efficiency at standard conditions for generator j at time t [dimensionless]
- `n_th_jt`: Actual thermal efficiency for generator j at time t [dimensionless]
- `restriction_factor_jt`: Availability/restriction factor for generator j at time t [0-1]

**Physical Meaning:**
- Maintains base-load; `mr_j` fraction always on
- Overrides economic dispatch for reliability/renewables/supply contracts

---

## 3. Technology-Specific Operational Constraints

### 3.1 **Electrical Power Generation** (Lines 152-157)
**Constraint Name:** `gen_el_jt`

**Mathematical Formulation:**
```
x_el_jt[j,t] = x_th_jt[j,t] / n_th_jt[j,t] × n_el_j[j]     ∀j,t
                         (where j not in j_chp or n_th_jt ≠ 0)
```
Where:
- `x_el_jt`: Electrical power output from generator j at time t [MW_el]
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `n_th_jt`: Actual thermal efficiency for generator j at time t [dimensionless]
- `n_el_j`: Electrical efficiency coefficient for generator j [dimensionless]

**Physical Meaning:**
- Links electric output to thermal output via efficiency ratios
- Performs mapping for power-to-heat, heat pumps, etc.
- Skip for CHP (handled separately) or zero thermal efficiency

**Implementation Notes:**
- Assumes fixed electric-to-thermal ratio per technology

---

### 3.2 **Solar Thermal Restriction** (Lines 210-213)
**Constraint Name:** `solar_restriction_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≤ Cap_j[j] × (radiation_t[t] / max_radiation)     ∀j ∈ j_st, t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `radiation_t`: Solar radiation at time t [W/m²]
- `max_radiation`: Maximum radiation value over the year [W/m²]
- `j_st`: Set of solar thermal generators

**Physical Meaning:**
- Caps solar output by radiation; scales to maximum recorded
- Linear approximation of solar production

---

### 3.3 **Waste Incineration Restriction** (Lines 216-219)
**Constraint Name:** `waste_incineration_restriction_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≤ x_th_cap_j[j]     ∀j ∈ j_waste, t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `x_th_cap_j`: Pre-installed thermal capacity for generator j [MW_th]
- `j_waste`: Set of waste incineration generators

**Physical Meaning:**
- Blocks expansion of waste incineration
- Maintains existing output

---

### 3.4 **CHP Generation Restriction 1 - Electrical Power Upper Bound** (Lines 222-229)
**Constraint Name:** `chp_geneartion_restriction1_jt`

**Mathematical Formulation:**
```
For j ∈ j_chp_se:
    sv_chp = (ratioPMaxFW - ratioPMax) / (ratioPMax × ratioPMaxFW)
    x_el_jt[j,t] ≤ Cap_j[j]/ratioPMax - sv_chp × x_th_jt[j,t]
```
Where:
- `x_el_jt`: Electrical power output from generator j at time t [MW_el]
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `Cap_j`: Installed thermal capacity of generator j [MW_th]
- `sv_chp`: Slope coefficient for extraction CHP [dimensionless]
- `ratioPMaxFW`: Ratio of max heat to power at full load for extraction CHP [dimensionless]
- `ratioPMax`: Ratio of max heat to power for extraction CHP [dimensionless]
- `j_chp_se`: Set of steam extraction CHP units

**Physical Meaning:**
- Models extraction back-pressure: higher heat cuts electric headroom
- Specific to steam extraction CHP; bounds form a parallelogram

**Implementation Notes:**
- `j_chp_se` = steam extraction; `j_chp_bp` = back-pressure

---

### 3.5 **CHP Generation Restriction 2 - Minimum Electrical Power** (Lines 231-234)
**Constraint Name:** `chp_geneartion_restriction2_jt`

**Mathematical Formulation:**
```
x_el_jt[j,t] ≥ P_min_el_chp     ∀j ∈ j_chp, t
```
Where:
- `x_el_jt`: Electrical power output from generator j at time t [MW_el]
- `P_min_el_chp`: Minimum electrical power output for CHP units [MW_el]
- `j_chp`: Set of CHP generators

**Physical Meaning:**
- Enforces minimum electrical output when CHP is on

---

### 3.6 **CHP Generation Restriction 3 - Heat-Power Coupling** (Lines 243-249)
**Constraint Name:** `chp_geneartion_restriction3_jt`

**Mathematical Formulation:**
```
For j ∈ j_chp_se:
    x_el_jt[j,t] ≥ x_th_jt[j,t] / ratioPMaxFW
For j ∈ j_chp_bp:
    x_el_jt[j,t] = x_th_jt[j,t] / n_th_jt[j,t] × n_el_j[j]
```
Where:
- `x_el_jt`: Electrical power output from generator j at time t [MW_el]
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `ratioPMaxFW`: Ratio of max heat to power at full load for extraction CHP [dimensionless]
- `n_th_jt`: Actual thermal efficiency for generator j at time t [dimensionless]
- `n_el_j`: Electrical efficiency coefficient for generator j [dimensionless]
- `j_chp_se`: Set of steam extraction CHP units
- `j_chp_bp`: Set of back-pressure CHP units

**Physical Meaning:**
- `j_chp_se`: electric power ≥ heat divided by extraction ratio
- `j_chp_bp`: fixed heat-to-power coupling

---

### 3.7 **CHP Generation Restriction 4 - Heat Upper Bound** (Lines 252-255)
**Constraint Name:** `chp_geneartion_restriction4_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≤ demand_th_t[t] + Σ_hs x_load_hs_t[hs,t]     ∀j ∈ j_chp, t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `demand_th_t`: Hourly thermal demand at time t [MW_th]
- `x_load_hs_t`: Net storage flow for heat storage hs at time t [MW_th]
- `j_chp`: Set of CHP generators

**Physical Meaning:**
- Caps CHP heat by demand plus available storage charging
- Avoids over-production

---

### 3.8 **CHP Generation Restriction 5 - Minimum Thermal Power** (Lines 236-239)
**Constraint Name:** `chp_geneartion_restriction5_jt`

**Mathematical Formulation:**
```
x_th_jt[j,t] ≥ Q_min_th_chp     ∀j ∈ j_chp, t
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `Q_min_th_chp`: Minimum thermal power output for CHP units [MW_th]
- `j_chp`: Set of CHP generators

**Physical Meaning:**
- Enforces minimum thermal output (commented out)

---

## 4. Storage Constraints

### 4.1 **Storage State Dynamics** (Lines 258-263)
**Constraint Name:** `storage_state_hs_t`

**Mathematical Formulation:**
```
For t = 1:
    store_level_hs_t[hs,1] = store_level_hs_t[hs,8760]
For t > 1:
    store_level_hs_t[hs,t] = store_level_hs_t[hs,t-1] × (1 - cap_losse_hs[hs]) + 
                              x_load_hs_t[hs,t-1] × n_hs[hs]
                                ∀hs, t
```
Where:
- `store_level_hs_t`: Energy level stored in heat storage hs at time t [MWh_th]
- `cap_losse_hs`: Hourly energy loss factor for heat storage hs [dimensionless]
- `x_load_hs_t`: Net storage flow for heat storage hs at time t [MW_th]
- `n_hs`: Charging efficiency for heat storage hs [dimensionless]

**Physical Meaning:**
- Hourly storage balance: previous level minus losses plus charge
- Hour 1 equals hour 8760
- `cap_losse_hs` = hourly loss; `n_hs` = efficiency

**Implementation Notes:**
- Net flow `x_load_hs_t` can be negative

---

### 4.2 **Storage Capacity Restriction** (Lines 267-272)
**Constraint Name:** `storage_capacity_restriction_hs`

**Mathematical Formulation:**
```
If inv_flag = True:
    Cap_hs[hs] ≥ cap_hs[hs]     ∀hs
If inv_flag = False:
    Cap_hs[hs] = cap_hs[hs]     ∀hs
```
Where:
- `Cap_hs`: Installed capacity of heat storage hs [MWh_th]
- `cap_hs`: Pre-installed capacity of heat storage hs [MWh_th]
- `inv_flag`: Flag indicating whether investment mode is enabled [boolean]

**Physical Meaning:**
- Investment: lower bound at existing; Dispatch: fixed capacity

---

### 4.3 **Storage Level Bounded** (Lines 276-278)
**Constraint Name:** `storage_state_capacity_restriction_hs_t`

**Mathematical Formulation:**
```
store_level_hs_t[hs,t] ≤ Cap_hs[hs]     ∀hs, t
```
Where:
- `store_level_hs_t`: Energy level stored in heat storage hs at time t [MWh_th]
- `Cap_hs`: Installed capacity of heat storage hs [MWh_th]

**Physical Meaning:**
- Storage never exceeds installed capacity

---

### 4.4 **Storage Charge Rate** (Lines 284-286)
**Constraint Name:** `load_hs_t_restriction`

**Mathematical Formulation:**
```
x_load_hs_t[hs,t] ≤ load_cap_hs[hs]     ∀hs, t
```
Where:
- `x_load_hs_t`: Net storage flow for heat storage hs at time t [MW_th] (positive=charging)
- `load_cap_hs`: Maximum charging capacity for heat storage hs [MW_th]

**Physical Meaning:**
- Caps charging power

---

### 4.5 **Storage Discharge Rate** (Lines 288-295)
**Constraint Name:** `unload_hs_t_restriction`

**Mathematical Formulation:**
```
x_load_hs_t[hs,t] ≥ -unload_cap_hs[hs]     ∀hs, t, flag=True
x_load_hs_t[hs,t] ≥ -store_level_hs_t[hs,t]     ∀hs, t, flag=False
```
Where:
- `x_load_hs_t`: Net storage flow for heat storage hs at time t [MW_th] (negative=discharging)
- `unload_cap_hs`: Maximum discharging capacity for heat storage hs [MW_th]
- `store_level_hs_t`: Energy level stored in heat storage hs at time t [MWh_th]

**Physical Meaning:**
- `flag=True`: discharge limited by rated power
- `flag=False`: discharge limited by current level

---

## 5. Operational Cost Constraints

### 5.1 **Ramp Magnitude** (Lines 297-302)
**Constraint Name:** `ramp_cost_jt`

**Mathematical Formulation:**
```
For t = 1:
    ramp_jt[j,1] = 0     ∀j
For t > 1:
    ramp_jt[j,t] ≥ x_th_jt[j,t] - x_th_jt[j,t-1]     ∀j, t
```
Where:
- `ramp_jt`: Ramp magnitude (upward change) for generator j at time t [MW_th]
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]

**Physical Meaning:**
- Captures upward ramps for penalties
- `ramp_jt` used in objective

**Implementation Notes:**
- Downward ramps typically not penalized

---

### 5.2 **Cold Start Detection** (Lines 304-309)
**Constraint Name:** `coldstart_rule_jt`

**Mathematical Formulation:**
```
For t = 1:
    coldstart_jt[j,1] = 1     ∀j
For t > 1:
    coldstart_jt[j,t] ≥ Active_jt[j,t] - Active_jt[j,t-1]     ∀j, t
```
Where:
- `coldstart_jt`: Binary variable indicating cold start for generator j at time t [0 or 1]
- `Active_jt`: Binary variable indicating if generator j is active/on at time t [0 or 1]

**Physical Meaning:**
- Flags 0→1 transitions
- Binary

**Implementation Notes:**
- Covers startup costs

---

## 6. Policy & Environmental Constraints

### 6.1 **Renewable Factor** (Lines 312-318)
**Constraint Name:** `renewable_factor`

**Mathematical Formulation:**
```
If Σⱼ rf_j[j] > 0:
    Σⱼ Σₜ (x_th_jt[j,t] + x_el_jt[j,t]) × rf_j[j] ≥ 
        rf_tot × Σⱼ Σₜ (x_th_jt[j,t] + x_el_jt[j,t])
```
Where:
- `x_th_jt`: Thermal heat output from generator j at time t [MW_th]
- `x_el_jt`: Electrical power output from generator j at time t [MW_el]
- `rf_j`: Renewable factor weight for generator j [dimensionless, 0-1]
- `rf_tot`: Total required renewable factor threshold [dimensionless, 0-1]

**Physical Meaning:**
- Renewable share ≥ target
- Weights applied per technology; total contribution checked

**Implementation Notes:**
- Skips if no weights defined

---

## Summary Statistics

**Total Constraints:** 23 active
- Energy balance: 1
- Capacity: 7
- Technology-specific: 8
- Storage: 5
- Operational cost: 2
- Policy: 1

**Commented/Disabled:** 2
- CHP minimum thermal power
- Certain must-run alternatives

**Decision Variables:**
- 9 continuous/discrete variables
- Binary: unit commitment, cold start

**Model Scope:**
- Temporal: 8,760 hours
- Technologies: CHP, heat pumps, boilers, solar, geothermal, storage, waste heat, P2H
- Operating modes: dispatch-only and capacity planning

---

## Variable Glossary

### Decision Variables
- **x_th_jt**: Thermal heat output from generator j at time t [MW_th]
- **x_el_jt**: Electrical power output from generator j at time t [MW_el]
- **Cap_j**: Installed thermal capacity of generator j [MW_th]
- **Cap_hs**: Installed capacity of heat storage hs [MWh_th]
- **x_load_hs_t**: Net storage flow for heat storage hs at time t [MW_th] (positive=charging, negative=discharging)
- **store_level_hs_t**: Energy level stored in heat storage hs at time t [MWh_th]
- **ramp_jt**: Ramp magnitude (upward change) for generator j at time t [MW_th]
- **Active_jt**: Binary variable indicating if generator j is active/on at time t [0 or 1]
- **coldstart_jt**: Binary variable indicating cold start for generator j at time t [0 or 1]

### Parameters
- **demand_th_t**: Hourly thermal demand at time t [MW_th]
- **demand_f**: Demand scaling factor [dimensionless]
- **max_demad**: Maximum hourly demand over the year [MW_th]
- **potential_j**: Maximum annual energy potential for generator j [MWh/yr]
- **pow_cap_j**: Pre-existing static power capacity limit for generator j [MW_th]
- **x_th_cap_j**: Pre-installed thermal capacity for generator j [MW_th]
- **cap_hs**: Pre-installed capacity of heat storage hs [MWh_th]
- **n_th_jt**: Actual thermal efficiency for generator j at time t [dimensionless]
- **n_th_nom_jt**: Nominal thermal efficiency at standard conditions for generator j at time t [dimensionless]
- **n_el_j**: Electrical efficiency coefficient for generator j [dimensionless]
- **n_hs**: Charging efficiency for heat storage hs [dimensionless]
- **restriction_factor_jt**: Availability/restriction factor for generator j at time t [0-1]
- **min_out_factor_j**: Minimum output factor as fraction of capacity for generator j [dimensionless]
- **mr_j**: Must-run fraction of capacity for generator j [dimensionless, 0-1]
- **radiation_t**: Solar radiation at time t [W/m²]
- **load_cap_hs**: Maximum charging capacity for heat storage hs [MW_th]
- **unload_cap_hs**: Maximum discharging capacity for heat storage hs [MW_th]
- **cap_losse_hs**: Hourly energy loss factor for heat storage hs [dimensionless]
- **P_min_el_chp**: Minimum electrical power output for CHP units [MW_el]
- **Q_min_th_chp**: Minimum thermal power output for CHP units [MW_th]
- **ratioPMaxFW**: Ratio of max heat to power at full load for extraction CHP [dimensionless]
- **ratioPMax**: Ratio of max heat to power for extraction CHP [dimensionless]
- **rf_j**: Renewable factor weight for generator j [dimensionless, 0-1]
- **rf_tot**: Total required renewable factor threshold [dimensionless, 0-1]
- **inv_flag**: Flag indicating whether investment mode is enabled [boolean]

### Technology Sets
- **j**: Set of all generators
- **j_hp**: Set of heat pumps
- **j_chp**: Set of CHP generators
- **j_chp_se**: Set of steam extraction CHP units
- **j_chp_bp**: Set of back-pressure CHP units
- **j_st**: Set of solar thermal generators
- **j_waste**: Set of waste incineration generators
- **j_hs**: Set of heat storage units
- **t**: Set of time periods [1-8760 hours]

### Other Notations
- **Σⱼ**: Summation over all generators j
- **Σ_hs**: Summation over all heat storage units hs
- **Σₜ**: Summation over all time periods t
- **∀j**: For all generators j
- **∀hs**: For all heat storage units hs
- **∀t**: For all time periods t

---

**End of Report**
