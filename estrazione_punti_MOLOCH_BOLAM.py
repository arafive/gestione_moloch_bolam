'''
Descrizione:
    
    Estrazione dei punti di MOLOCH sfc, MOLOCH in quota e BOLAM (in quota)

'''

import os
import time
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
elif computer == 'enerclim01':
    HD_dir = '/run/media/danielec/Caradhras'
elif 'leonardo' in computer:
    HD_dir = '/leonardo_scratch/large/userexternal/dcarnev1'
else:
    raise Exception(f'{computer} non è un\'opzione.')

# --------------------
# --------------------

modello, tipo_di_bolam          = 'MOLOCH_sfc', 'bo08' # MOLOCH_sfc, MOLOCH_prs, BOLAM - bo08, bo10
range_date                      = pd.date_range('2019-06-01 00:00:00', '2023-07-10 00:00:00', freq='1D')
variabile                       = 'pr1h_sfc'
cartella_campi                  = f'{HD_dir}/Campi_estratti_{modello}'
regione, df_coordinate_stazioni = 'Liguria', pd.read_csv(f'{HD_dir}/MOLOCH/OMIRL_da_Marco/Dati_postprocessati/df_coordinate_Liguria.csv', index_col=0)

if modello in ['MOLOCH_sfc', 'MOLOCH_prs']:
    df_gridlat_0_modello = pd.read_csv(f'{HD_dir}/df_gridlat_0_{modello}.csv', index_col=0)
    df_gridlon_0_modello = pd.read_csv(f'{HD_dir}/df_gridlon_0_{modello}.csv', index_col=0)
elif modello == 'BOLAM':
    df_gridlat_0_modello = pd.read_csv(f'{HD_dir}/df_gridlat_0_{modello}_{tipo_di_bolam}.csv', index_col=0)
    df_gridlon_0_modello = pd.read_csv(f'{HD_dir}/df_gridlon_0_{modello}_{tipo_di_bolam}.csv', index_col=0)
    
cartella_output_estrazione_punti = f'{HD_dir}/Punti_estratti_{modello}/{regione}/{variabile}'
os.makedirs(cartella_output_estrazione_punti, exist_ok=True)

nome_modello = modello.split('_')[0]

# --------------------
# --------------------

for stazione in df_coordinate_stazioni.index:
    
    if os.path.exists(f'{cartella_output_estrazione_punti}/{stazione}.csv'):
        print(f'{cartella_output_estrazione_punti}/{stazione}.csv esiste già. Continuo.')
        continue
    
    # --------------------
    # --------------------
    
    lat_stazione = df_coordinate_stazioni.loc[stazione, 'Latitude']
    lon_stazione = df_coordinate_stazioni.loc[stazione, 'Longitude']
    
    distanze = (np.abs(df_gridlon_0_modello.values - lon_stazione) + np.abs(df_gridlat_0_modello.values - lat_stazione))
    indici_dist_minime = np.where(distanze == np.min(distanze))
    
    # lon_griglia_stazione = df_gridlon_0_modello.iloc[indici_dist_minime]
    # lat_griglia_stazione = df_gridlat_0_modello.iloc[indici_dist_minime]
    
    # print(f'Lon stazione {lon_stazione}, lon modello {lon_griglia_stazione}, indici {indici_dist_minime}')
    # print(f'Lat stazione {lat_stazione}, lon modello {lat_griglia_stazione}, indici {indici_dist_minime}')
    
    # --------------------
    # --------------------
    
    istanti_iniziali_modello = sorted(os.listdir(f'{cartella_campi}/{variabile}'))
    if modello in ['MOLOCH_sfc', 'MOLOCH_prs']:
        flt = [f'+{x:02d}h' for x in range(49)]
    elif modello == 'BOLAM':
        flt = [f'+{x:02d}h' for x in range(0,75,3)]
    
    df_stazione = pd.DataFrame(np.nan, index=range_date, columns=flt)

    for istante_iniziale in istanti_iniziali_modello:
        print(f'{stazione} [{df_coordinate_stazioni.index.tolist().index(stazione)+1}/{len(df_coordinate_stazioni)}] - {istante_iniziale} [{istanti_iniziali_modello.index(istante_iniziale)+1}/{len(istanti_iniziali_modello)}]')
        lista_previsioni = sorted(os.listdir(f'{cartella_campi}/{variabile}/{istante_iniziale}'))
        istante_iniziale_fmt = pd.to_datetime(istante_iniziale, format='%Y-%m-%d_%H%M%S')
        
        for p, previsione in zip(flt, lista_previsioni):
            # print(f'{stazione} [{df_coordinate_stazioni.index.tolist().index(stazione)+1}/{len(df_coordinate_stazioni)}] - {istante_iniziale} [{istanti_iniziali_modello.index(istante_iniziale)+1}/{len(istanti_iniziali_modello)}] - {p} [{flt.index(p)+1}/{len(flt)}]')
            df_previsione = pd.read_csv(f'{cartella_campi}/{variabile}/{istante_iniziale}/{previsione}', index_col=0)
            df_stazione.loc[istante_iniziale_fmt, p] = df_previsione.values[indici_dist_minime][0]
            
    # --------------------
    # --------------------
        
    df_stazione.to_csv(f'{cartella_output_estrazione_punti}/{stazione}.csv', mode='w', header=True, index=True, na_rep=np.nan)

print('\n\nDone')
