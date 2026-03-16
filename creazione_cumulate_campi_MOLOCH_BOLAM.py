'''
Descrizione:
    
    Creazione dei campi cumulati di precipitazione MOLOCH sfc, MOLOCH degradato e BOLAM

'''

import os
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

modello         = 'MOLOCH_sfc' # MOLOCH_sfc, MOLOCH_prs, BOLAM
variabile       = 'pr1h_sfc'
cumulate     = [1, 3, 6, 12, 24]
# sr_range_date   = pd.Series(index=pd.date_range('2019-06-01 01:00:00', '2023-07-10 00:00:00', freq='1H'))# + pd.DateOffset(hours=+1))
range_giorni = pd.date_range('2019-06-01 00:00:00', '2023-07-10 00:00:00', freq='1D')

nome_modello = modello.split('_')[0]

assert os.path.exists(f'{HD_dir}/Campi_estratti_{modello}/{variabile}'), 'controlla il nome della variabile in accoppiata con il modello'

# --------------------
# --------------------

for cum in cumulate:
    if nome_modello == 'MOLOCH' and cum == 1:
        continue
    if nome_modello == 'BOLAM' and cum in [1, 3]:
        continue
    
    nome_nuova_variabile_cumulata = f"pr{cum}h_{variabile.split('_')[1]}"

    for giorno in range_giorni:
        giorno_fmt = f'{giorno.year}-{giorno.month:02d}-{giorno.day:02d}_{giorno.hour:02d}{giorno.minute:02d}{giorno.second:02d}'
        cartella_giorno = f'{HD_dir}/Campi_estratti_{modello}/{variabile}/{giorno_fmt}'
        
        if not os.path.exists(cartella_giorno):
            print(f'La cartella {cartella_giorno} non esiste. Continuo.')
            continue
        
        cartella_output_cumulate_giorno = f'{HD_dir}/Campi_estratti_{modello}/{nome_nuova_variabile_cumulata}/{giorno_fmt}'
        os.makedirs(cartella_output_cumulate_giorno, exist_ok=True)
        
        lista_istanti = sorted(os.listdir(cartella_giorno))[1:] # scarto il file dell'analisi
        
        print(f'{giorno} [{range_giorni.tolist().index(giorno)+1}/{len(range_giorni)}] - Cumulata +{cum}h [{cumulate.index(cum)+1}/{len(cumulate)}]')
        
        if nome_modello == 'MOLOCH':
            lista_i = np.arange(0, len(lista_istanti)+cum, cum)
        if nome_modello == 'BOLAM':
            lista_i = np.arange(0, len(lista_istanti)+int(cum/3), int(cum/3))
            
        lista_j = lista_i[1:]
        
        for i, j in zip(lista_i, lista_j):
            nome_file_campo_cumulato = f"{nome_nuova_variabile_cumulata}_{lista_istanti[i:j][-1].split('_',2)[-1]}"
            
            if os.path.exists(f'{cartella_output_cumulate_giorno}/{nome_file_campo_cumulato}'):
                print(f'Il file {cartella_output_cumulate_giorno}/{nome_file_campo_cumulato} esiste già. Continuo.')
                continue
            
            lista_df_campi_singoli = [pd.read_csv(f'{cartella_giorno}/{x}', index_col=0) for x in lista_istanti[i:j]]
            df_campo_cumulato = pd.DataFrame(0, index=lista_df_campi_singoli[0].index, columns=lista_df_campi_singoli[0].columns)
            
            # TODO dovrei fare un controllo qualità dei dati: togliere le precipitazioni <0 e i valori troppo alti per essere veri
            # !!! Il controllo lo posso fare dopo quando estraggo i punti
            
            for df in lista_df_campi_singoli:
                df_campo_cumulato = df_campo_cumulato + df
            
            # plt.imshow(df_campo_cumulato, vmin=0, vmax=10)
            # plt.title(nome_file_campo_cumulato)
            # plt.show()
            # plt.close()
            
            df_campo_cumulato.to_csv(f'{cartella_output_cumulate_giorno}/{nome_file_campo_cumulato}', mode='w', index=True, header=True, na_rep=np.nan)

print('\n\nDone')
