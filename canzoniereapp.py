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

  def replace_chord(match):
    accordo = match.group(0)
    for flat, sharp in flat_map.items():
      if accordo.startswith(flat):
        accordo = sharp + accordo[len(flat) :]

    sorted_notes = sorted(notes, key=len, reverse=True)
    root = None
    suffix = ""
    for note in sorted_notes:
      if accordo.startswith(note):
        root = note
        suffix = accordo[len(note) :]
        break

    if not root:
      return accordo

    idx = notes.index(root)
    new_idx = (idx + semitoni) % 12
    return notes[new_idx] + suffix

  return re.sub(chord_regex, replace_chord, testo)


# Inizializzazione dello stato
if "canzoni" not in st.session_state:
  st.session_state["canzoni"] = carica_canzoni()

if "scalette" not in st.session_state:
  st.session_state["scalette"] = carica_scalette()

# Stile visivo personalizzato
st.markdown(
    """
    <style>
    .stButton>button {
        width: 100%;
        border-radius: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🎸 Il Mio Canzoniere")

menu = st.sidebar.selectbox(
    "Scegli una sezione",
    ["Sfoglia Canzoni", "Aggiungi Canzone", "Gestione Raccolte", "Crea Scaletta"],
)

st.sidebar.markdown("---")
modalita_scura = st.sidebar.toggle("🌙 Modalità Scura Testo", value=True)
st.sidebar.caption(
    f"📊 Totale brani in repertorio: **{len(st.session_state['canzoni'])}**"
)

canzoni = st.session_state["canzoni"]

raccolte_esistenti = sorted(
    list(
        set(
            c.get("raccolta", "Generale")
            for c in canzoni
            if c.get("raccolta")
        )
    )
)
if not raccolte_esistenti:
  raccolte_esistenti = ["Generale"]

# ---------------------------------------------------------
# SEZIONE 1: SFOGLIA CANZONI
# ---------------------------------------------------------
if menu == "Sfoglia Canzoni":
  st.subheader("📚 Il tuo Repertorio")

  if not canzoni:
    st.info(
        "Non hai ancora aggiunto nessuna canzone. Usa il menu a lato per"
        " aggiungerne una!"
    )
  else:
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
      ricerca = st.text_input("🔍 Cerca titolo o artista").lower()
    with col2:
      filtro_raccolta = st.selectbox(
          "📂 Raccolta", ["Tutte"] + raccolte_esistenti
      )
    with col3:
      solo_preferiti = st.checkbox("⭐ Preferiti")

    canzoni_filtrate = []
    for c in canzoni:
      match_testo = (
          ricerca in c["titolo"].lower() or ricerca in c["artista"].lower()
      )
      match_raccolta = (
          filtro_raccolta == "Tutte"
          or c.get("raccolta", "Generale") == filtro_raccolta
      )
      match_pref = not solo_preferiti or c.get("preferita", False)

      if match_testo and match_raccolta and match_pref:
        canzoni_filtrate.append(c)

    canzoni_filtrate = sorted(canzoni_filtrate, key=lambda x: x["titolo"].lower())

    st.write(f"Trovate **{len(canzoni_filtrate)}** canzoni.")
    st.divider()

    for c in canzoni_filtrate:
      stella = "⭐" if c.get("preferita", False) else "☆"
      with st.expander(
          f"{stella} **{c['titolo']}** — *{c['artista']}* ("
          f"{c.get('tonalita', 'N/D')})"
      ):
        col_info1, col_info2 = st.columns([3, 1])
        with col_info1:
          raccolta_corrente = c.get("raccolta", "Generale")
          tonalita_corrente = c.get("tonalita", "N/D")
          st.markdown(
              f"""
                    <div style="margin-bottom: 10px;">
                        <span style="background-color: #e0f2fe; color: #0369a1; padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: bold;">📂 {raccolta_corrente}</span>
                        <span style="background-color: #fef3c7; color: #92400e; padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: bold; margin-left: 5px;">🎵 {tonalita_corrente}</span>
                    </div>
                    """,
              unsafe_allow_html=True,
          )
        with col_info2:
          nuovo_stato = not c.get("preferita", False)
          if st.button(
              "⭐ Preferita" if not c.get("preferita") else "❌ Togli",
              key=f"pref_{c['titolo']}",
          ):
            c["preferita"] = nuovo_stato
            aggiorna_preferita(c["titolo"], nuovo_stato)
            st.rerun()

        st.write("---")

        col_tr1, col_tr2 = st.columns(2)
        with col_tr1:
          sistema_notazione = st.selectbox(
              "🌐 Sistema Accordi",
              [
                  "Inglese (C, D, E)",
                  "Italiano (Do, Re, Mi)",
                  "Ceco (H=Si, B=Sib)",
              ],
              key=f"notazione_{c['titolo']}",
          )
        with col_tr2:
          trasponi = st.selectbox(
              "🎚️ Semitoni",
              [0, 1, 2, 3, 4, 5, 6, -1, -2, -3, -4, -5, -6],
              key=f"tr_{c['titolo']}",
              format_func=lambda x: f"{x:+d} semitoni" if x != 0 else "Originale",
          )

        testo_mostrato = c["testo"]
        if trasponi != 0:
          testo_mostrato = traspone_accordi(
              c["testo"], trasponi, sistema_notazione
          )

        if modalita_scura:
          bg_color = "#1e1e1e"
          text_color = "#f8f9fa"
          border_color = "#333333"
        else:
          bg_color = "#f8f9fa"
          text_color = "#212529"
          border_color = "#e9ecef"

        st.markdown(
            f"""
                <div style="
                    background-color: {bg_color}; 
                    padding: 20px; 
                    border-radius: 10px; 
                    border: 1px solid {border_color};
                    font-family: monospace;
                    white-space: pre-wrap;
                    color: {text_color};
                    font-size: 15px;
                    line-height: 1.6;
                    margin-top: 10px;
                    margin-bottom: 15px;
                ">{testo_mostrato}</div>
                """,
            unsafe_allow_html=True,
        )

        testo_esportazione = (
            f"Titolo: {c['titolo']}\nArtista: {c['artista']}\nTonalità:"
            f" {c.get('tonalita', '-')}\nRaccolta:"
            f" {c.get('raccolta', 'Generale')}\n\n{testo_mostrato}"
        )
        st.download_button(
            label="📥 Scarica Canzone (.txt)",
            data=testo_esportazione,
            file_name=f"{c['titolo']} - {c['artista']}.txt",
            mime="text/plain",
            key=f"down_{c['titolo']}",
        )

        if st.button(f"🗑️ Elimina '{c['titolo']}'", key=f"del_{c['titolo']}"):
          elimina_canzone_db(c["titolo"])
          st.session_state["canzoni"] = carica_canzoni()
          st.success(f"Canzone '{c['titolo']}' eliminata!")
          st.rerun()

# ---------------------------------------------------------
# SEZIONE 2: AGGIUNGI CANZONE
# ---------------------------------------------------------
elif menu == "Aggiungi Canzone":
  st.subheader("➕ Inserisci una Nuova Canzone")

  with st.form("form_aggiungi", clear_on_submit=True):
    titolo = st.text_input("Titolo della Canzone *")
    artista = st.text_input("Artista / Gruppo *")
    tonalita = st.text_input("Tonalità (es. Sol, Em, C)")
    is_preferita = st.checkbox("Segna subito come Preferita ⭐")

    opzioni_raccolta = raccolte_esistenti + ["+ Nuova Raccolta..."]
    scelta_r = st.selectbox("Raccolta", opzioni_raccolta)

    nuova_raccolta = ""
    if scelta_r == "+ Nuova Raccolta...":
      nuova_raccolta = st.text_input("Nome della nuova raccolta")

    testo = st.text_area(
        "Testo e Accordi (consigliato inserire gli accordi sopra le parole)",
        height=300,
    )

    submit = st.form_submit_button("Salva nel Canzoniere")

    if submit:
      if not titolo or not testo:
        st.error("Il Titolo e il Testo sono obbligatori!")
      else:
        if scelta_r == "+ Nuova Raccolta...":
          raccolta_finale = (
              nuova_raccolta.strip() if nuova_raccolta else "Generale"
          )
        else:
          raccolta_finale = scelta_r

        duplicata = any(
            c["titolo"].lower() == titolo.lower() for c in canzoni
        )
        if duplicata:
          st.warning(f"Esiste già una canzone con il titolo '{titolo}'.")
        else:
          nuova_canzone = {
              "titolo": titolo,
              "artista": artista if artista else "Autore Sconosciuto",
              "tonalita": tonalita if tonalita else "-",
              "raccolta": raccolta_finale,
              "testo": testo,
              "preferita": is_preferita,
          }
          salva_aggiungi_canzone(nuova_canzone)
          st.session_state["canzoni"] = carica_canzoni()
          st.success(
              f"Canzone '{titolo}' aggiunta con successo alla raccolta"
              f" '{raccolta_finale}'!"
          )

# ---------------------------------------------------------
# SEZIONE 3: GESTIONE RACCOLTE
# ---------------------------------------------------------
elif menu == "Gestione Raccolte":
  st.subheader("📂 Gestione delle tue Raccolte")

  with st.form("form_nuova_raccolta"):
    st.write("### Crea una nuova raccolta vuota")
    nome_nuova = st.text_input("Nome della nuova raccolta")
    crea_btn = st.form_submit_button("Crea Raccolta")

    if crea_btn:
      if not nome_nuova.strip():
        st.error("Inserisci un nome valido per la raccolta.")
      elif nome_nuova in raccolte_esistenti:
        st.warning("Esiste già una raccolta con questo nome.")
      else:
        canzone_dummy = {
            "titolo": f"Benvenuto in {nome_nuova.strip()}",
            "artista": "Sistema",
            "tonalita": "-",
            "raccolta": nome_nuova.strip(),
            "testo": "Canzone segnaposto. Puoi eliminarla o modificarla.",
            "preferita": False,
        }
        salva_aggiungi_canzone(canzone_dummy)
        st.session_state["canzoni"] = carica_canzoni()
        st.success(f"Raccolta '{nome_nuova.strip()}' creata con successo!")
        st.rerun()

  st.divider()

  for r in raccolte_esistenti:
    canzoni_nella_raccolta = [
        c for c in canzoni if c.get("raccolta", "Generale") == r
    ]
    num_canzoni = len(canzoni_nella_raccolta)

    with st.expander(f"📁 {r} ({num_canzoni} canzoni)"):
      col_a, col_b = st.columns(2)

      with col_a:
        nuovo_nome = st.text_input(
            "Rinomina raccolta", value=r, key=f"rename_{r}"
        )
        if st.button("Aggiorna Nome", key=f"btn_rename_{r}"):
          if nuovo_nome.strip() and nuovo_nome != r:
            aggiorna_raccolta_db(r, nuovo_nome.strip())
            st.session_state["canzoni"] = carica_canzoni()
            st.success(f"Raccolta rinominata in '{nuovo_nome.strip()}'!")
            st.rerun()

      with col_b:
        st.write("")
        st.write("")
        if r != "Generale":
          if st.button(f"🗑️ Elimina Raccolta", key=f"del_rec_{r}"):
            sposta_canzoni_in_generale(r)
            st.session_state["canzoni"] = carica_canzoni()
            st.success(
                f"Raccolta '{r}' eliminata. Canzoni spostate in 'Generale'."
            )
            st.rerun()
        else:
          st.caption("La raccolta 'Generale' non può essere eliminata.")

# ---------------------------------------------------------
# SEZIONE 4: CREA SCALETTA
# ---------------------------------------------------------
elif menu == "Crea Scaletta":
  st.subheader("🎼 Generatore di Scalette")
  st.write(
      "Seleziona le canzoni dal tuo repertorio per creare la scaletta di una"
      " serata."
  )

  with st.form("form_scaletta"):
    nome_scaletta = st.text_input(
        "Nome della Scaletta (es. Live Acustico, Serata al Pub)"
    )
    titoli_disponibili = [c["titolo"] for c in canzoni]
    canzoni_selezionate = st.multiselect(
        "Seleziona i brani in ordine",
        titoli_disponibili,
        placeholder="Scegli le canzoni...",
    )

    salva_sc = st.form_submit_button("💾 Salva Scaletta")

    if salva_sc:
      if not nome_scaletta.strip():
        st.error("Inserisci un nome per la scaletta.")
      elif not canzoni_selezionate:
        st.warning("Seleziona almeno una canzone.")
      else:
        salva_scaletta_db(nome_scaletta.strip(), canzoni_selezionate)
        st.session_state["scalette"] = carica_scalette()
        st.success(f"Scaletta '{nome_scaletta}' salvata con successo!")

  st.divider()
  st.subheader("📋 Le tue Scalette Salvate")

  scalette_esistenti = st.session_state["scalette"]
  if not scalette_esistenti:
    st.info("Non hai ancora creato nessuna scaletta.")
  else:
    for idx, sc in enumerate(scalette_esistenti):
      with st.expander(f"🎶 {sc['titolo']} ({len(sc['brani'])} brani)"):
        for i, brano_titolo in enumerate(sc["brani"], 1):
          st.write(f"**{i}.** {brano_titolo}")

        if st.button(f"🗑️ Elimina Scaletta", key=f"del_sc_{idx}"):
          elimina_scaletta_db(sc["id"])
          st.session_state["scalette"] = carica_scalette()
          st.success("Scaletta eliminata!")
          st.rerun()

