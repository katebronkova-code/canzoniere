import json
import re
from supabase import create_client
import streamlit as st

# Configurazione della pagina
st.set_page_config(
    page_title="Il Mio Canzoniere", page_icon="🎸", layout="centered"
)


# Inizializzazione client Supabase tramite st.secrets
@st.cache_resource
def init_supabase():
  url = st.secrets["SUPABASE_URL"]
  key = st.secrets["SUPABASE_KEY"]
  return create_client(url, key)


supabase = init_supabase()


# ---------------------------------------------------------
# FUNZIONI DI CARICAMENTO E SALVATAGGIO CON SUPABASE (DEBUG)
# ---------------------------------------------------------
def carica_canzoni():
  try:
    response = supabase.table("canzoni").select("*").execute()
    data = response.data
    for c in data:
      if "preferita" not in c or c["preferita"] is None:
        c["preferita"] = False
    return data
  except Exception as e:
    st.error(f"Errore nel caricamento delle canzoni: {e}")
    return []


def salva_aggiungi_canzone(canzone):
  try:
    print("--- TENTATIVO DI SALVATAGGIO ---")
    print("Dati inviati:", canzone)

    response = (
        supabase.table("canzoni")
        .upsert(canzone, on_conflict="titolo")
        .execute()
    )

    print("Risposta completa da Supabase:", response)
    print("Dati restituiti:", getattr(response, "data", "Nessun dato"))

    st.success("Funzione di salvataggio eseguita! Controlla il terminale.")
  except Exception as e:
    print("ERRORE CATTURATO NEL TRY-EXCEPT:", str(e))
    st.error(f"Errore nel salvataggio della canzone: {e}")


def aggiorna_preferita(titolo, preferita):
  try:
    supabase.table("canzoni").update({"preferita": preferita}).eq(
        "titolo", titolo
    ).execute()
  except Exception as e:
    st.error(f"Errore nell'aggiornamento: {e}")


def elimina_canzone_db(titolo):
  try:
    supabase.table("canzoni").delete().eq("titolo", titolo).execute()
  except Exception as e:
    st.error(f"Errore nell'eliminazione: {e}")


def aggiorna_raccolta_db(vecchia_raccolta, nuova_raccolta):
  try:
    supabase.table("canzoni").update({"raccolta": nuova_raccolta}).eq(
        "raccolta", vecchia_raccolta
    ).execute()
  except Exception as e:
    st.error(f"Errore nell'aggiornamento della raccolta: {e}")


def sposta_canzoni_in_generale(raccolta):
  try:
    supabase.table("canzoni").update({"raccolta": "Generale"}).eq(
        "raccolta", raccolta
    ).execute()
  except Exception as e:
    st.error(f"Errore nello spostamento delle canzoni: {e}")


def carica_scalette():
  try:
    response = supabase.table("scalette").select("*").execute()
    return response.data
  except Exception as e:
    st.error(f"Errore nel caricamento delle scalette: {e}")
    return []


def salva_scaletta_db(nome, brani):
  try:
    supabase.table("scalette").insert({"titolo": nome, "brani": brani}).execute()
  except Exception as e:
    st.error(f"Errore nel salvataggio della scaletta: {e}")


def elimina_scaletta_db(scaletta_id):
  try:
    supabase.table("scalette").delete().eq("id", scaletta_id).execute()
  except Exception as e:
    st.error(f"Errore nell'eliminazione della scaletta: {e}")


# ---------------------------------------------------------
# FUNZIONE DI TRASPOSIZIONE MULTI-NOTAZIONE
# ---------------------------------------------------------
def traspone_accordi(testo, semitoni, notazione):
  if semitoni == 0:
    return testo

  if notazione == "Italiano (Do, Re, Mi)":
    notes = [
        "Do",
        "Do#",
        "Re",
        "Re#",
        "Mi",
        "Fa",
        "Fa#",
        "Sol",
        "Sol#",
        "La",
        "La#",
        "Si",
    ]
    flat_map = {}
    chord_regex = r"\b(Do|Re|Mi|Fa|Sol|La|Si)(?:#|b)?(?:m|maj|min|dim|aug|7|9|11|13|sus|add)*\b"
  elif notazione == "Ceco (H=Si, B=Sib)":
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "B", "H"]
    flat_map = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#"}
    chord_regex = r"\b([A-H][#b]?)(?:m|maj|min|dim|aug|7|9|11|13|sus|add)*\b"
  else:
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    flat_map = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
    chord_regex = r"\b([A-G][#b]?)(?:m|maj|min|dim|aug|7|9|11|13|sus|add)*\b"
