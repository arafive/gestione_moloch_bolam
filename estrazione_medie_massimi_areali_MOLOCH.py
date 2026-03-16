'''
Descrizione:

    Estrazione di:
        - medie areali di MOLOCH_sfc su una griglia, centrata nel punto stazione, di larghezza (Delta_x_BOLAM, Delta_y_BOLAM)
        - massimo puntuale di MOLOCH_sfc su una griglia, centrata nel punto stazione, di larghezza (3*Delta_x_BOLAM, 3*Delta_y_BOLAM)

    dove Delta_x_BOLAM e Delta_y_BOLAM valgono 8.3 km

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

from haversine import haversine

from cartopy.io.shapereader import Reader
from cartopy.feature import ShapelyFeature

shapefile_regioni = '/home/daniele/Documenti/NCL/Mark1/Shapefiles/GADM_Italy/gadm36_ITA_shp/gadm36_ITA_1.shp'

# --------------------
# --------------------

computer = os.popen('hostname').read().split()[0]
if computer == 'skaftafell':
    HD_dir = '/media/daniele/Caradhras'
    work_dir = '/home/daniele/ARPAL/Gestione_MOLOCH_BOLAM'
elif computer == 'enerclim01':
    HD_dir = '/run/media/danielec/Caradhras'
    work_dir = HD_dir
elif 'leonardo' in computer:
    HD_dir = '/leonardo_scratch/large/userexternal/dcarnev1'
    work_dir = HD_dir
else:
    raise Exception(f'{computer} non è un\'opzione.')

# --------------------
# --------------------

modello                         = 'MOLOCH_sfc'
variabile                       = 'pr3h_sfc' # Questo script vale solo per la precipitazione
# TODO la precipitazione deve dinentare tri-orario per confrontarla con il BOLAM
cartella_campi                  = f'{HD_dir}/Campi_estratti_{modello}/{variabile}'
range_giorni                    = pd.date_range('2019-06-01 00:00:00', '2023-07-10 00:00:00', freq='1D')
step_delta_piccolo              = 3
step_delta_grande               = 10
regione, df_coordinate_stazioni = 'Liguria', pd.read_csv(f'{HD_dir}/MOLOCH/OMIRL_da_Marco/Dati_postprocessati/df_coordinate_Liguria.csv', index_col=0)

df_gridlat_0_modello = pd.read_csv(f'{work_dir}/df_gridlat_0_{modello}.csv', index_col=0)
df_gridlon_0_modello = pd.read_csv(f'{work_dir}/df_gridlon_0_{modello}.csv', index_col=0)

cartella_output_estrazione_areali = f'{HD_dir}/Areali_estratti_{modello}/{regione}'
os.makedirs(cartella_output_estrazione_areali, exist_ok=True)

nome_modello = modello.split('_')[0]

assert os.path.exists(f'{HD_dir}/Punti_estratti_{modello}/{regione}/{variabile}'), 'controlla il nome della variabile in accoppiata con il modello'
assert variabile == 'pr3h_sfc', 'per ora lo script funziona solo per pr3h_sfc'
assert nome_modello == 'MOLOCH', 'per ora lo script funziona solo per il MOLOCH'

# --------------------
# --------------------

''' Studio della griglia
lista_stazioni = df_coordinate_stazioni.index.tolist()

for stazione in lista_stazioni:
    if not f'{stazione}.csv' in os.listdir(f'{HD_dir}/Punti_estratti_{modello}/{regione}/{variabile}'):
        continue

    lat_stazione_test, lon_stazione_test = df_coordinate_stazioni.loc[stazione, 'Latitude'], df_coordinate_stazioni.loc[stazione, 'Longitude']

    ax = plt.axes(projection=cartopy.crs.PlateCarree())
    # ax.set_extent([0, 25, 30, 50]) # Italia
    # ax.set_extent([7.2, 10.3, 43.6, 45]) # Liguria
    # ax.set_extent([8.4, 9.5, 43.9, 44.7]) # Genova
    # ax.set_extent([8.7, 9.2, 44.2, 44.6]) # Genova Zoom
    ax.set_extent([lon_stazione_test-0.4, lon_stazione_test+0.4, lat_stazione_test-0.3, lat_stazione_test+0.3]) # Zoom adattivo

    shape_regioni = ShapelyFeature(Reader(shapefile_regioni).geometries(), cartopy.crs.PlateCarree(), facecolor='none', lw=0.75)
    ax.add_feature(shape_regioni)

    plt.plot(lon_stazione_test, lat_stazione_test, markersize=12, marker='.', c='tab:blue', alpha=1, markeredgecolor='none')

    distanze = (np.abs(df_gridlon_0_modello.values - lon_stazione_test) + np.abs(df_gridlat_0_modello.values - lat_stazione_test))
    indici_dist_minime = np.where(distanze == np.min(distanze))
    lat_modello_test, lon_modello_test = df_gridlat_0_modello.iloc[indici_dist_minime], df_gridlon_0_modello.iloc[indici_dist_minime]

    plt.plot(lon_modello_test, lat_modello_test, markersize=12, marker='.', c='tab:red', alpha=1, markeredgecolor='none')

    # intorno al punto del modello più vicino al punto stazione, prendo +3 punti a Nord/Sud/Est/Ovest
    lat_griglia_Delta_piccolo = df_gridlat_0_modello.iloc[indici_dist_minime[0][0]-step_delta_piccolo:indici_dist_minime[0][0]+step_delta_piccolo+1,indici_dist_minime[1][0]-step_delta_piccolo:indici_dist_minime[1][0]+step_delta_piccolo+1].values.ravel()
    lon_griglia_Delta_piccolo = df_gridlon_0_modello.iloc[indici_dist_minime[0][0]-step_delta_piccolo:indici_dist_minime[0][0]+step_delta_piccolo+1,indici_dist_minime[1][0]-step_delta_piccolo:indici_dist_minime[1][0]+step_delta_piccolo+1].values.ravel()

    for lat_griglia_piccolo, lon_griglia_piccolo in zip(lat_griglia_Delta_piccolo, lon_griglia_Delta_piccolo):
        plt.plot(lon_griglia_piccolo, lat_griglia_piccolo, markersize=5, marker='s', c='tab:orange', alpha=1, markeredgecolor='none', zorder=-1)

    # intorno al punto del modello più vicino al punto stazione, prendo +step_delta_grande punti a Nord/Sud/Est/Ovest
    lat_griglia_Delta_grande = df_gridlat_0_modello.iloc[indici_dist_minime[0][0]-step_delta_grande:indici_dist_minime[0][0]+step_delta_grande+1,indici_dist_minime[1][0]-step_delta_grande:indici_dist_minime[1][0]+step_delta_grande+1].values.ravel()
    lon_griglia_Delta_grande = df_gridlon_0_modello.iloc[indici_dist_minime[0][0]-step_delta_grande:indici_dist_minime[0][0]+step_delta_grande+1,indici_dist_minime[1][0]-step_delta_grande:indici_dist_minime[1][0]+step_delta_grande+1].values.ravel()

    for lat_griglia_grande, lon_griglia_grande in zip(lat_griglia_Delta_grande, lon_griglia_Delta_grande):
        plt.plot(lon_griglia_grande, lat_griglia_grande, markersize=5, marker='.', c='tab:green', alpha=1, markeredgecolor='none', zorder=-1)

    plt.title(f"{df_coordinate_stazioni.loc[stazione, 'Name']}, rosso: punto più vicino")
    plt.show()
    plt.close()

'''

for stazione in df_coordinate_stazioni.index:

    # --------------------
    # --------------------

    # Coordinate della stazione
    lat_stazione, lon_stazione = df_coordinate_stazioni.loc[stazione, 'Latitude'], df_coordinate_stazioni.loc[stazione, 'Longitude']

    distanze = (np.abs(df_gridlon_0_modello.values - lon_stazione) + np.abs(df_gridlat_0_modello.values - lat_stazione))
    indici_dist_minime = np.where(distanze == np.min(distanze))
    lat_modello, lon_modello = df_gridlat_0_modello.iloc[indici_dist_minime].iloc[0].iloc[0], df_gridlon_0_modello.iloc[indici_dist_minime].iloc[0].iloc[0]

    ### --- Dominio della zona dove calcolare la media areale
    punti_dominio_Delta_piccolo_alto_sinista  = (indici_dist_minime[0]-step_delta_piccolo, indici_dist_minime[1]-step_delta_piccolo)
    punti_dominio_Delta_piccolo_basso_sinista = (indici_dist_minime[0]+step_delta_piccolo, indici_dist_minime[1]-step_delta_piccolo)
    punti_dominio_Delta_piccolo_alto_destra   = (indici_dist_minime[0]-step_delta_piccolo, indici_dist_minime[1]+step_delta_piccolo)
    # punti_dominio_Delta_piccolo_basso_destra  = (indici_dist_minime[0]+step_delta_piccolo, indici_dist_minime[1]+step_delta_piccolo)

    ### --- Dominio della zona dove trovare il massimo areale
    punti_dominio_Delta_grande_alto_sinista  = (indici_dist_minime[0]-step_delta_grande, indici_dist_minime[1]-step_delta_grande)
    punti_dominio_Delta_grande_basso_sinista = (indici_dist_minime[0]+step_delta_grande, indici_dist_minime[1]-step_delta_grande)
    punti_dominio_Delta_grande_alto_destra   = (indici_dist_minime[0]-step_delta_grande, indici_dist_minime[1]+step_delta_grande)
    # punti_dominio_Delta_grande_basso_destra  = (indici_dist_minime[0]+step_delta_grande, indici_dist_minime[1]+step_delta_grande)

    # --------------------
    # --------------------

    flt = [f'+{x:02d}h' for x in range(3,49,3)]
    df_stazione = pd.DataFrame(np.nan, columns=flt, index=range_giorni).astype(str)

    if os.path.exists(f'{cartella_output_estrazione_areali}/{stazione}.csv'):
        print(f'Il file {cartella_output_estrazione_areali}/{stazione}.csv esiste già. Continuo.')
        continue

    for giorno in range_giorni:
        print(f'{stazione} [{df_coordinate_stazioni.index.tolist().index(stazione)+1}/{len(df_coordinate_stazioni)}] - {giorno} [{range_giorni.tolist().index(giorno)+1}/{len(range_giorni)}]')
        giorno_fmt = f'{giorno.year}-{giorno.month:02d}-{giorno.day:02d}_{giorno.hour:02d}{giorno.minute:02d}{giorno.second:02d}'
        cartella_giorno = f'{cartella_campi}/{giorno_fmt}'

        if not os.path.exists(cartella_giorno):
            print(f'La cartella {cartella_giorno} non esiste. Continuo.')
            continue

        lista_dati_cartella_giorno = sorted(os.listdir(cartella_giorno))

        for istante_flt, dato in zip(flt, lista_dati_cartella_giorno):
            df_dato = pd.read_csv(f'{cartella_giorno}/{dato}', index_col=0)

            df_dominio_piccolo = df_dato.iloc[punti_dominio_Delta_piccolo_alto_sinista[0][0]:punti_dominio_Delta_piccolo_basso_sinista[0][0]+1, punti_dominio_Delta_piccolo_alto_sinista[1][0]:punti_dominio_Delta_piccolo_alto_destra[1][0]+1]
            df_dominio_grande  = df_dato.iloc[punti_dominio_Delta_grande_alto_sinista[0][0]:punti_dominio_Delta_grande_basso_sinista[0][0]+1, punti_dominio_Delta_grande_alto_sinista[1][0]:punti_dominio_Delta_grande_alto_destra[1][0]+1]

            ### --- Calcolo la media della precipitazione cumulata su df_dominio_piccolo
            media_prec_dominio_piccolo = df_dominio_piccolo.values.sum() / (df_dominio_piccolo.shape[0] * df_dominio_piccolo.shape[0])

            ### --- Trovo gli indici che hanno il massimo cumulato

            ### Faccio un check se tutti i valori non sono uguali a zero
            if (df_dominio_piccolo == 0).all().all():
                max_prec_dominio_grande      = 0
                dist_max_prec_dominio_grande = np.nan

            else:
                max_prec_dominio_grande = df_dominio_grande.max().max()
                riga_max_prec_dominio_grande = df_dominio_grande.idxmax().loc[df_dominio_grande.max().idxmax()]
                colonna_max_prec_dominio_grande = df_dominio_grande.idxmax(axis=1).loc[df_dominio_grande.max(axis=1).idxmax()]

                lat_max, lon_max = df_gridlat_0_modello.loc[riga_max_prec_dominio_grande, colonna_max_prec_dominio_grande], df_gridlon_0_modello.loc[riga_max_prec_dominio_grande, colonna_max_prec_dominio_grande]
                dist_max_prec_dominio_grande = haversine((lat_stazione, lon_stazione), (lat_max, lon_max)) # in km

                try:
                    assert max_prec_dominio_grande == df_dato.loc[riga_max_prec_dominio_grande, colonna_max_prec_dominio_grande]
                except AssertionError:
                    print(f'Massimo trovato: {max_prec_dominio_grande}')
                    print(f'Massimo dal dominio grande: {df_dato.loc[riga_max_prec_dominio_grande, colonna_max_prec_dominio_grande]}')
                    media_prec_dominio_piccolo = np.nan
                    max_prec_dominio_grande = np.nan
                    dist_max_prec_dominio_grande = np.nan

            df_stazione.loc[giorno, istante_flt] = f'{np.round(media_prec_dominio_piccolo,3)};{np.round(float(max_prec_dominio_grande),3)};{np.round(dist_max_prec_dominio_grande,3)}'

    df_stazione.to_csv(f'{cartella_output_estrazione_areali}/{stazione}.csv', mode='w', index=True, header=True, na_rep=np.nan)

print('\n\nDone')
