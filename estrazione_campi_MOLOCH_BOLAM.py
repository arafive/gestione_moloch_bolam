'''
Descrizione:
    
    Estrazione dei campi di MOLOCH sfc, MOLOCH in quota e BOLAM (in quota)

'''

import os
import time
import cfgrib
import cartopy

import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt

from tabulate import tabulate
from joblib import Parallel
from joblib import delayed
from datetime import timedelta

# --------------------
# -------------------- 

computer = os.popen('hostname').read().split()[0]
if computer == 'skaftafell':
    HD_dir = '/media/daniele/Caradhras'
elif 'miniera' in computer:
    HD_dir = '/project/meteo/DanieleC/Modelli_Meteo'
elif computer == 'enerclim01':
    HD_dir = '/run/media/danielec/Caradhras'
elif 'leonardo' in computer:
    HD_dir = '/leonardo_scratch/large/userexternal/dcarnev1'
else:
    raise Exception(f'{computer} non è un\'opzione.')

# --------------------
# --------------------
    
modello                = 'MOLOCH_sfc' # MOLOCH_sfc, MOLOCH_prs, BOLAM
nome_modello           = modello.split('_')[0]
grado_arrotondamento   = 3
motore                 = 'pynio'
cartella_dati_modello  = f"{HD_dir}/{nome_modello}"
range_date             = pd.date_range('2019-06-01 00:00:00', '2023-12-31 00:00:00', freq='1D')

variabili_MOLOCH_sfc   = {
                          # 'TMP_P0_L103_GRLL0':['2t_sfc', 'Temperature', 'K'],
                          # # 'DPT_P0_L103_GRLL0':['2d_sfc', 'Dew point temperature', 'K'],
                          # # 'LAPR_P0_L1_GRLL0':['lr_sfc', 'Lapse rate', 'K m-1'],
                          # # 'SPFH_P0_L103_GRLL0':['2q_sfc', 'Specific humidity', 'kg kg-1'],
                          # # 'RH_P0_L103_GRLL0':['2h_sfc', 'Relative humidity', '%'],
                          # 'UGRD_P0_L103_GRLL0':['u_sfc', 'U-component of wind', 'm s-1'], # ci sono 4 livelli (vedi la coordinata "lv_HTGL0")
                          # 'VGRD_P0_L103_GRLL0':['v_sfc', 'V-component of wind', 'm s-1'], # ci sono 4 livelli (vedi la coordinata "lv_HTGL0")
                          # # 'PRMSL_P0_L101_GRLL0':['p_sfc', 'Pressure reduced to MSL', 'Pa'],
                          # 'TCDC_P0_L1_GRLL0':['tcc_sfc', 'Total cloud cover', '%'],
                          'APCP_P8_L1_GRLL0_acc60min':['pr1h_sfc', 'Total precipitation', 'kg m-2'],
                          }

variabili_MOLOCH_prs   = {
                          'TMP_P0_L100_GRLL0':['t_prs', 'Temperature', 'K'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          'TMP_P0_L103_GRLL0':['2t_prs', 'Temperature', 'K'],
                          'EPOT_P0_L100_GRLL0':['ept_prs', 'Equivalent potential temperature', 'K'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # # 'LAPR_P0_L1_GRLL0':['lr_prs', 'Lapse rate', 'K m-1'],
                          'SPFH_P0_L100_GRLL0':['q_prs', 'Specific humidity', 'kg kg-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          'RH_P0_L103_GRLL0':['2h_prs', 'Relative humidity', '%'],
                          'UGRD_P0_L100_GRLL0':['u_prs', 'U-component of wind', 'm s-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          'VGRD_P0_L100_GRLL0':['v_prs', 'V-component of wind', 'm s-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          'UGRD_P0_L103_GRLL0':['10u_prs', 'U-component of wind', 'm s-1'],
                          'VGRD_P0_L103_GRLL0':['10v_prs', 'V-component of wind', 'm s-1'],
                          'PRMSL_P0_L101_GRLL0':['p_prs', 'Pressure reduced to MSL', 'Pa'],
                          'HGT_P0_L100_GRLL0':['gpt_prs', 'Geopotential height', 'gpm'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          'HPBL_P0_L1_GRLL0':['pbl_prs', 'Planetary boundary layer height', 'm'],
                          'TCDC_P0_L1_GRLL0':['tcc_prs', 'Total cloud cover', '%'],
                          'LCDC_P0_L1_GRLL0':['lcc_prs', 'Low cloud cover', '%'],
                          'MCDC_P0_L1_GRLL0':['mcc_prs', 'Medium cloud cover', '%'],
                          'HCDC_P0_L1_GRLL0':['hcc_prs', 'High cloud cover', '%'],
                          'CAPE_P0_L1_GRLL0':['cape_prs', 'Convective available potential energy', 'J kg-1'],
                          'CIN_P0_L1_GRLL0':['cin_prs', 'Convective inhibition', 'J kg-1'],
                          # # 'MTERH_P0_L1_GRLL0':['mth_prs', 'Model terrain height', 'm'],
                          'APCP_P8_L1_GRLL0_acc3h':['pr3h_sfc', 'Total precipitation', 'kg m-2'],
                          }

variabili_BOLAM        = {
                          # 'TMP_P0_L100_GRLL0':['t_bo', 'Temperature', 'K'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # 'TMP_P0_L103_GRLL0':['2t_bo', 'Temperature', 'K'],
                          # 'EPOT_P0_L100_GRLL0':['ept_bo', 'Equivalent potential temperature', 'K'], # Solo a 850 hPa
                          # # 'LAPR_P0_L1_GRLL0':['lr_bo', 'Lapse rate', 'K m-1'],
                          # 'SPFH_P0_L100_GRLL0':['q_bo', 'Specific humidity', 'kg kg-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # 'RH_P0_L103_GRLL0':['2h_bo', 'Relative humidity', '%'],
                          # 'UGRD_P0_L100_GRLL0':['u_bo', 'U-component of wind', 'm s-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # 'VGRD_P0_L100_GRLL0':['v_bo', 'V-component of wind', 'm s-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # 'UGRD_P0_L103_GRLL0':['10u_bo', 'U-component of wind', 'm s-1'],
                          # 'VGRD_P0_L103_GRLL0':['10v_bo', 'V-component of wind', 'm s-1'],
                          # 'PVORT_P0_L100_GRLL0':['pv_bo', 'Potential vorticity', 'K m2 kg-1 s-1'], # sui livelli di pressione (vedi la coordinata "lv_ISBL1")
                          # 'PRMSL_P0_L101_GRLL0':['p_bo', 'Pressure reduced to MSL', 'Pa'],
                          # 'HGT_P0_L100_GRLL0':['gpt_bo', 'Geopotential height', 'gpm'], # sui livelli di pressione (vedi la coordinata "lv_ISBL0")
                          # 'TCDC_P0_L1_GRLL0':['tcc_bo', 'Total cloud cover', '%'],
                          # 'LCDC_P0_L1_GRLL0':['lcc_bo', 'Low cloud cover', '%'],
                          # 'MCDC_P0_L1_GRLL0':['mcc_bo', 'Medium cloud cover', '%'],
                          # 'HCDC_P0_L1_GRLL0':['hcc_bo', 'High cloud cover', '%'],
                          # 'CAPE_P0_L1_GRLL0':['cape_bo', 'Convective available potential energy', 'J kg-1'],
                          # # 'MTERH_P0_L1_GRLL0':['mth_bo', 'Model terrain height', 'm'],
                          'APCP_P8_L1_GRLL0_acc3h':['pr3h_bo', 'Total precipitation', 'kg m-2'],
                          }

# --------------------
# --------------------

for data in range_date:
    cartella_data = f"{HD_dir}/{nome_modello}/{data.year}/{data.month:02d}/{data.day:02d}"
    
    if not os.path.exists(cartella_data):
        print(f'Non esiste la cartella {cartella_data}. Continuo.')
        continue
    
    if modello == 'MOLOCH_sfc':
        dataset = xr.open_mfdataset(f'{cartella_data}/molita15sfc_{data.year}{data.month:02d}{data.day:02d}00.grib2', engine=motore)
        # dataset = cfgrib.open_datasets(f'{cartella_data}/molita15sfc_{data.year}{data.month:02d}{data.day:02d}00.grib2')
        # !!! Se uso cfgrib non mi da problemi tipo filter_by_keys, ma mi genera una lista di Dataset
        # sss
        dict_variabili = variabili_MOLOCH_sfc
    elif modello == 'MOLOCH_prs':
        dataset = xr.open_mfdataset(f'{cartella_data}/molita15_{data.year}{data.month:02d}{data.day:02d}00.grib2', engine=motore)
        dict_variabili = variabili_MOLOCH_prs
    elif modello == 'BOLAM':
        quale_bolam = [x for x in os.listdir(cartella_data) if x.endswith('.grib2')]
        assert len(quale_bolam) == 1
        quale_bolam = quale_bolam[0]
        dataset = xr.open_mfdataset(f'{cartella_data}/{quale_bolam}', engine=motore)
        dict_variabili = variabili_BOLAM
        
    ''' Per stampare le variabili che sono dentro "dataset"
    lista_variabili = [x for x in dataset]
    for variabile in lista_variabili:
        # print(f'\n\n ---\n *** {variabile}\n {dataset[variabile]} ---\n\n')
        print(f'\n\n ---\n *** {variabile}\n ---\n\n')
        for attributo in dataset[variabile].attrs.items():
            print(attributo)
    '''

    # --------------------
    # --------------------
    
    if modello == 'MOLOCH_sfc':
        livelli_modello = dataset.coords['lv_HTGL0']

    elif modello == 'MOLOCH_prs':
        livelli_modello = dataset.coords['lv_ISBL0']
        
    elif modello == 'BOLAM':
        lv_ISBL1 = dataset.coords['lv_ISBL1']
        lv_ISBL0 = dataset.coords['lv_ISBL0']
        
    gridlat_0 = dataset.coords['gridlat_0']
    gridlon_0 = dataset.coords['gridlon_0']
    forecast_time0 = dataset.coords['forecast_time0']
        
    # --------------------
    # --------------------

    gridlon_0_values = np.rot90(gridlon_0.values.T, 1)
    gridlat_0_values = np.rot90(gridlat_0.values.T, 1)
    
    df_gridlon_0 = pd.DataFrame(gridlon_0_values)
    df_gridlat_0 = pd.DataFrame(gridlat_0_values)
    
    if modello == 'BOLAM':
        bo8_bo10 = quale_bolam.split('_')[0]
        df_gridlon_0.to_csv(f'{HD_dir}/df_gridlon_0_{modello}_{bo8_bo10}.csv', mode='w')
        df_gridlat_0.to_csv(f'{HD_dir}/df_gridlat_0_{modello}_{bo8_bo10}.csv', mode='w')
    else:
        df_gridlon_0.to_csv(f'{HD_dir}/df_gridlon_0_{modello}.csv', mode='w')
        df_gridlat_0.to_csv(f'{HD_dir}/df_gridlat_0_{modello}.csv', mode='w')
    
    # --------------------
    # --------------------
    
    if modello == 'MOLOCH_sfc' or modello == 'MOLOCH_prs':
        forecast_time0_values = [data + pd.DateOffset(minutes=int(x)) for x in forecast_time0.values / np.timedelta64(1, 'h')] # np.timedelta64(1, 'h') serve per convertire forecast_time0 in minuti
    elif modello == 'BOLAM':
        forecast_time0_values = [data + pd.DateOffset(hours=int(x)) for x in forecast_time0.values / np.timedelta64(1, 'h')] # np.timedelta64(1, 'h') serve per convertire forecast_time0 in minuti
        
    ''' Studio della griglia
    ax = plt.axes(projection=cartopy.crs.PlateCarree())
    ax.add_feature(cartopy.feature.BORDERS, lw=0.5)
    ax.coastlines(lw=0.5)
    
    if modello == 'MOLOCH_sfc' or modello == 'MOLOCH_prs':
        ax.set_extent([0, 25, 30, 50])
    elif modello == 'BOLAM':
        ax.set_extent([-25, 45, 26.5, 69])
        
    ### Li plotta tutti
    for i, j in zip(gridlon_0_values, gridlat_0_values):
        plt.plot(i, j, markersize=0.1, marker='.', c='tab:blue', alpha=0.1, markeredgecolor='none')
        
    ### Plotta solo gli estremi
    plt.plot(gridlon_0_values[0][0], gridlat_0_values[0][0], markersize=15, marker='.', c='tab:orange', alpha=1, markeredgecolor='none')
    plt.plot(gridlon_0_values[-1][0], gridlat_0_values[-1][0], markersize=15, marker='.', c='tab:green', alpha=1, markeredgecolor='none')
    plt.plot(gridlon_0_values[0][-1], gridlat_0_values[0][-1], markersize=15, marker='.', c='tab:red', alpha=1, markeredgecolor='none')
    plt.plot(gridlon_0_values[-1][-1], gridlat_0_values[-1][-1], markersize=15, marker='.', c='tab:purple', alpha=1, markeredgecolor='none')
    
    plt.title(modello)
    plt.savefig(f'{HD_dir}/griglia_{modello}.png', dpi=600, format='png', bbox_inches='tight')
    
    plt.show()
    plt.close()
    '''
    
    cartella_output_estrazione_campi = f'{HD_dir}/Campi_estratti_{modello}'
    os.makedirs(cartella_output_estrazione_campi, exist_ok=True)

    for variabile in dict_variabili:
        
        ds_variabile = dataset[variabile]
        
        # print(f'\n\n {variabile}')
        # print(ds_variabile)
        # print('\n\n')
        # continue
    
        # stop
        
        nome_corto_variabile = dict_variabili[variabile][0]
        
        cartella_output_estrazione_campi_variabile = f"{cartella_output_estrazione_campi}/{nome_corto_variabile}/{str(data).replace(':','').replace(' ','_')}"
        os.makedirs(cartella_output_estrazione_campi_variabile, exist_ok=True)

        print(f'{variabile} [{list(dict_variabili.keys()).index(variabile)+1}/{len(dict_variabili)}] - {nome_corto_variabile} - {modello} - initial_time: {data} [{list(range_date).index(data)+1}/{len(range_date)}]')
        for flt, flt_fmt in zip(forecast_time0, forecast_time0_values):
            
            if modello == 'MOLOCH_sfc' and variabile in ['UGRD_P0_L103_GRLL0', 'VGRD_P0_L103_GRLL0']:
                livello = 10 # [10, 30, 50, 100]
                ds_variabile = ds_variabile.sel(lv_HTGL0 = livello)
                nome_df_output = f"{livello}{nome_corto_variabile}_{str(flt_fmt).replace(':','').replace(' ','_')}"
                
            elif modello == 'MOLOCH_prs' and variabile in ['TMP_P0_L100_GRLL0', 'EPOT_P0_L100_GRLL0', 'SPFH_P0_L100_GRLL0', 'UGRD_P0_L100_GRLL0', 'VGRD_P0_L100_GRLL0', 'HGT_P0_L100_GRLL0']:
                livello = 85000 # [30000., 50000., 70000., 85000., 90000., 92500., 95000., 97500., 100000.]
                ds_variabile = ds_variabile.sel(lv_ISBL0 = livello)
                nome_df_output = f"{livello}{nome_corto_variabile}_{str(flt_fmt).replace(':','').replace(' ','_')}"
                
            elif modello == 'BOLAM' and variabile in ['TMP_P0_L100_GRLL0', 'SPFH_P0_L100_GRLL0', 'UGRD_P0_L100_GRLL0', 'VGRD_P0_L100_GRLL0', 'HGT_P0_L100_GRLL0']:
                livello = 85000 # [20000., 30000., 50000., 70000., 85000., 90000., 92500., 95000., 97500., 100000.]
                ds_variabile = ds_variabile.sel(lv_ISBL0 = livello)
                nome_df_output = f"{livello}{nome_corto_variabile}_{str(flt_fmt).replace(':','').replace(' ','_')}"

            elif modello == 'BOLAM' and variabile in ['PVORT_P0_L100_GRLL0']:
                livello = 30000 # [15000., 20000., 30000., 50000., 70000., 85000., 92500.]
                ds_variabile = ds_variabile.sel(lv_ISBL1 = livello)
                nome_df_output = f"{livello}{nome_corto_variabile}_{str(flt_fmt).replace(':','').replace(' ','_')}"
            
            else:
                if modello == 'MOLOCH_sfc' or modello == 'MOLOCH_prs':
                    nome_df_output = f"{nome_corto_variabile}_{str(flt_fmt).replace(':','').replace(' ','_')}"
                elif modello == 'BOLAM':
                    nome_df_output = f"{nome_corto_variabile}_{bo8_bo10}_{str(flt_fmt).replace(':','').replace(' ','_')}"
            
            # --------------------
            # --------------------
            
            if os.path.exists(f"{cartella_output_estrazione_campi_variabile}/{nome_df_output}.csv"):
                print(f' * FLT: {flt_fmt} [{forecast_time0_values.index(flt_fmt)+1}/{len(forecast_time0_values)}] esiste già. Continuo.')
                continue
            
            ds_variabile_tempo = ds_variabile.loc[flt].values
            ds_variabile_tempo_ruotata = np.rot90(ds_variabile_tempo.T, 1)
            
            ''' Per provare un plot con un punto stazione. Funziona.
            plt.imshow(ds_variabile_tempo_ruotata, cmap='binary')
            
            lon_stazione = 8.94
            lat_stazione = 44.41
            
            distanze = (np.abs(gridlon_0_values - lon_stazione) + np.abs(gridlat_0_values - lat_stazione))
            indici_dist_minime = np.where(distanze == np.min(distanze))
            
            lon_griglia_stazione = gridlon_0_values[indici_dist_minime]
            lat_griglia_stazione = gridlat_0_values[indici_dist_minime]
            
            # print(f'Lon stazione {lon_stazione}, lon modello {lon_griglia_stazione}, indici {indici_dist_minime}')
            # print(f'Lat stazione {lat_stazione}, lon modello {lat_griglia_stazione}, indici {indici_dist_minime}')
            
            plt.plot(indici_dist_minime[1], indici_dist_minime[0], markersize=10, marker='.', c='tab:red', alpha=1, markeredgecolor='none')
            plt.colorbar()
            
            plt.title(f"{modello} - {nome_df_output.rsplit('_', 2)[0]} - {flt_fmt}")
            
            plt.show()
            plt.close()
            '''
            df_variabile_tempo_ruotata = pd.DataFrame(ds_variabile_tempo_ruotata).round(grado_arrotondamento)
            df_variabile_tempo_ruotata.to_csv(f"{cartella_output_estrazione_campi_variabile}/{nome_df_output}.csv", mode='w', na_rep=np.nan, index=True, header=True)
            
            print(f' * FLT: {flt_fmt} [{forecast_time0_values.index(flt_fmt)+1}/{len(forecast_time0_values)}]')
            
        # sss

print('\n\nDone')
