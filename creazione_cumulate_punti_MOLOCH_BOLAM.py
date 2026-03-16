'''
Descrizione:
    
    Creazione dei punti cumulati di precipitazione MOLOCH sfc, MOLOCH degradato e BOLAM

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

modello         = 'BOLAM' # MOLOCH_sfc, MOLOCH_prs, BOLAM
variabile       = 'pr3h_bo'
regione         = 'Liguria'
cumulate     = [1, 3, 6, 12, 24]
# soglie_cumulata = [3, 6, 12, 24] # Soglie di validità del dato. [3, 6, 12, 24] è la condizione più restrittiva: deve esserci tutto

nome_modello = modello.split('_')[0]

assert os.path.exists(f'{HD_dir}/Punti_estratti_{modello}/{regione}/{variabile}'), 'controlla il nome della variabile in accoppiata con il modello'

for cum in cumulate:
    if nome_modello == 'MOLOCH' and cum == 1:
        continue
    if nome_modello == 'BOLAM' and cum in [1, 3]:
        continue
    
    os.makedirs(f"{HD_dir}/Punti_estratti_{modello}/{regione}/pr{cum}h_{variabile.split('_')[1]}", exist_ok=True)

# --------------------
# --------------------

cartella_file_stazioni = f'{HD_dir}/Punti_estratti_{modello}/{regione}/{variabile}'
lista_file_stazioni = sorted(os.listdir(cartella_file_stazioni))

for stazione in lista_file_stazioni:
    file_stazione_base = pd.read_csv(f'{cartella_file_stazioni}/{stazione}', index_col=0, parse_dates=True)
    file_stazione_base = file_stazione_base.drop('+00h', axis=1) # tolgo la colonna dell'analisi
    
    # TODO dovrei fare un controllo qualità dei dati: togliere le precipitazioni <0 e i valori troppo alti per essere veri
    
    for cum in cumulate:
        if nome_modello == 'MOLOCH' and cum == 1:
            continue
        if nome_modello == 'BOLAM' and cum in [1, 3]:
            continue
    
        print(f"{stazione} [{lista_file_stazioni.index(stazione)+1}/{len(lista_file_stazioni)}] - Cumulata +{cum}h [{cumulate.index(cum)+1}/{len(cumulate)}]")
        cartella_output_cumulate = f"{HD_dir}/Punti_estratti_{modello}/{regione}/pr{cum}h_{variabile.split('_')[1]}"
        
        istante_finale = int(file_stazione_base.columns[-1].replace('+', '').replace('h', ''))
        colonne_cumulata = [f'+{x:02d}h' for x in np.arange(cum, istante_finale+cum, cum)]
        df_cumulata = pd.DataFrame()
        
        if nome_modello == 'MOLOCH':
            lista_i = np.arange(0, istante_finale+cum, cum)
        if nome_modello == 'BOLAM':
            lista_i = np.arange(0, istante_finale+int(cum/3), int(cum/3))
            
        lista_j = lista_i[1:]
        
        for col_cum, i, j in zip(colonne_cumulata, lista_i, lista_j):
            df_somma_cumulata = file_stazione_base.iloc[:, i:j].sum(axis=1, skipna=False) # non uso un controllo sulle cumulate, se c'è un NaN butto tutto. È più semplice.
            # print(i, j, file_stazione_base.iloc[:, i:j].columns.tolist())
            df_somma_cumulata.name = col_cum
            df_cumulata = pd.concat([df_cumulata, df_somma_cumulata], axis=1)
    
        df_cumulata.to_csv(f'{cartella_output_cumulate}/{stazione}', mode='w', index=True, header=True, na_rep=np.nan)    

print('\n\nDone')
