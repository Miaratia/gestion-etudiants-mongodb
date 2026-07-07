import streamlit as st
from pymongo import MongoClient
from bson.objectid import ObjectId

# 1. Connexion sécurisée à MongoDB Atlas
if "MONGODB_URI" in st.secrets:
    MONGO_URI = st.secrets["MONGODB_URI"]
else:
    # Ton lien Atlas complet pré-configuré avec ton mot de passe
    MONGO_URI = "mongodb+srv://larissavololonirina7_db_user:tMylw9sPeCD2PhCm@cluster0.uussumt.mongodb.net/?appName=Cluster0"

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client["gestion_ecole"]
    collection = db["etudiants"]
except Exception as e:
    st.error(f"❌ Erreur de connexion à la base de données : {e}")

# Configuration visuelle de la page Streamlit
st.set_page_config(page_title="Gestion des Étudiants", page_icon="🎓", layout="wide")

st.title("🎓 Système de Gestion des Étudiants")
st.caption("Application connectée en temps réel à MongoDB Atlas")

# Gestion des états de modification (Session State)
if "edit_mode" not in st.session_state:
    st.session_state.edit_mode = False
if "edit_id" not in st.session_state:
    st.session_state.edit_id = None

# --- BARRE LATÉRALE : FORMULAIRE POUR L'ACTION AJOUTER OU MODIFIER ---
st.sidebar.header("📝 Formulaire Étudiant")

# Si on est en mode modification, on pré-remplit les champs avec les données actuelles de MongoDB
if st.session_state.edit_mode:
    st.sidebar.subheader("🔄 Modifier les informations")
    etudiant_actuel = collection.find_one({"_id": ObjectId(st.session_state.edit_id)})
    if etudiant_actuel:
        nom_val = etudiant_actuel.get("nom", "")
        prenom_val = etudiant_actuel.get("prenom", "")
        age_val = int(etudiant_actuel.get("age", 18))
        classe_val = etudiant_actuel.get("classe", "")
        moyenne_val = float(etudiant_actuel.get("moyenne", 0.0))
    else:
        st.session_state.edit_mode = False
        st.rerun()
else:
    st.sidebar.subheader("➕ Ajouter un nouvel étudiant")
    nom_val = ""
    prenom_val = ""
    age_val = 18
    classe_val = ""
    moyenne_val = 0.0

# Construction du Formulaire d'interaction
with st.sidebar.form("form_etudiant", clear_on_submit=not st.session_state.edit_mode):
    nom = st.text_input("Nom", value=nom_val)
    prenom = st.text_input("Prénom", value=prenom_val)
    age = st.number_input("Âge", min_value=1, max_value=100, value=age_val, step=1)
    classe = st.text_input("Classe", value=classe_val)
    moyenne = st.number_input("Moyenne (/20)", min_value=0.0, max_value=20.0, value=moyenne_val, step=0.1)
    
    # Le bouton change de nom dynamiquement selon l'action
    if st.session_state.edit_mode:
        bouton_action = st.form_submit_button("Bouton : Modifier")
    else:
        bouton_action = st.form_submit_button("Bouton : Ajouter")

# Logique de traitement lors du clic sur le bouton du formulaire
if bouton_action:
    if nom and prenom and classe:
        if st.session_state.edit_mode:
            # --- ACTION : MODIFIER DANS MONGODB ---
            collection.update_one(
                {"_id": ObjectId(st.session_state.edit_id)},
                {"$set": {
                    "nom": nom,
                    "prenom": prenom,
                    "age": int(age),
                    "classe": classe,
                    "moyenne": float(moyenne)
                }}
            )
            st.sidebar.success("✅ Étudiant modifié avec succès !")
            st.session_state.edit_mode = False
            st.session_state.edit_id = None
            st.rerun()
        else:
            # --- ACTION : AJOUTER DANS MONGODB ---
            nouvel_etudiant = {
                "nom": nom,
                "prenom": prenom,
                "age": int(age),
                "classe": classe,
                "moyenne": float(moyenne)
            }
            collection.insert_one(nouvel_etudiant)
            st.sidebar.success(f"✅ Étudiant {prenom} {nom} ajouté !")
            st.rerun()
    else:
        st.sidebar.warning("⚠️ Veuillez remplir les champs obligatoires (Nom, Prénom, Classe).")

# Option pour quitter le mode modification sans enregistrer
if st.session_state.edit_mode:
    if st.sidebar.button("Annuler la modification"):
        st.session_state.edit_mode = False
        st.session_state.edit_id = None
        st.rerun()


# --- SECTION PRINCIPALE : BOUTON RECHERCHE ET AFFICHAGE DES RÉSULTATS ---
st.subheader("🔍 Bouton : Recherche & Liste des étudiants")

# Zone de saisie pour la recherche
recherche = st.text_input("Tapez un Nom ou Prénom pour filtrer la liste en temps réel")

# Requête MongoDB dynamique basée sur la saisie
if recherche:
    query = {
        "$or": [
            {"nom": {"$regex": recherche, "$options": "i"}},
            {"prenom": {"$regex": recherche, "$options": "i"}}
        ]
    }
    liste_etudiants = list(collection.find(query))
else:
    liste_etudiants = list(collection.find())

# Affichage des étudiants sous forme de fiches interactives avec boutons d'actions individuels
if len(liste_etudiants) > 0:
    for et  in liste_etudiants:
        with st.container():
            col_info, col_mod, col_suppr = st.columns([6, 1, 1])
            
            with col_info:
                st.markdown(f"**🎓 {et['prenom']} {et['nom']}** | Classe : `{et['classe']}` | Âge : `{et['age']} ans` | Moyenne : **{et['moyenne']}/20**")
            
            with col_mod:
                # --- SÉLECTION DE L'ÉTUDIANT POUR LA MODIFICATION ---
                if st.button("Modifier ✏️", key=f"mod_{et['_id']}"):
                    st.session_state.edit_mode = True
                    st.session_state.edit_id = str(et["_id"])
                    st.rerun()
                    
            with col_suppr:
                # --- ACTION : SUPPRIMER DE MONGODB ---
                if st.button("Supprimer 🗑️", key=f"suppr_{et['_id']}"):
                    collection.delete_one({"_id": et["_id"]})
                    st.toast(f"❌ {et['prenom']} {et['nom']} a été supprimé.")
                    st.rerun()
            st.markdown("---")
else:
    st.info("Aucun étudiant trouvé ou enregistré dans MongoDB Atlas.")