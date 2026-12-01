# ALKAY RENT CAR — version locale MVP

Application locale de démonstration construite avec Flask + SQLite. Elle permet de tester les comptes, les voitures, les demandes de réservation, un paiement simulé, les codes secrets, les états des lieux, les documents, les réclamations et la validation administrateur.

## Démarrage depuis Android sans PC
Consultez `GUIDE_TELEPHONE.md`. Le projet est configuré pour être lancé dans un environnement cloud depuis l'application Replit ou son site mobile.

## 1) Installation (Windows)
1. Installer Python 3.10 ou plus récent depuis https://www.python.org/downloads/
2. Décompresser le dossier.
3. Ouvrir le dossier `ALKAY_RENT_CAR_LOCAL`.
4. Double-cliquer sur `install_windows.bat`.
5. Puis double-cliquer sur `start_windows.bat`.
6. Ouvrir http://127.0.0.1:5000 dans le navigateur.

## 2) Installation (Mac / Linux)
Dans un terminal, depuis ce dossier :
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Ouvrir http://127.0.0.1:5000

## Comptes de démonstration
- Admin : admin@alkay.local / Admin12345!
- Agence : agence@alkay.local / Agence12345!
- Créer un compte client depuis « Inscription ».

Changez immédiatement les mots de passe de démonstration avant tout usage réel.

## Fonctionnalités présentes
- Rôles client, agence et administrateur.
- Création de compte et connexion avec mots de passe hachés.
- Catalogue de voitures, filtre par ville et catégorie.
- Réservation avec dates, CIN et permis.
- Calcul du prix, acompte de 30% et commission de 9%.
- Paiement de démonstration explicitement non réel.
- Code de remise A1234 généré aléatoirement, vérifié côté serveur.
- États de réservation : en attente, confirmée démo, remise, retour, absent.
- Déclaration d'état des lieux (kilométrage, carburant, photos, notes, accord).
- Chargement local de documents d'agence et de véhicules.
- Validation des agences, voitures, documents et clôture des réclamations.

## Limites importantes — ne pas utiliser en production
Cette version est un MVP local pour tester les parcours. Elle ne traite aucun vrai paiement et n'envoie aucun SMS ou WhatsApp. Le code secret est visible dans l'espace client de démonstration. Les notifications, l'anti-CSRF, les contrôles de disponibilité anti-double-réservation, l'autorisation fine des fichiers, les sauvegardes, les journaux d'audit et le durcissement de sécurité doivent être ajoutés avant une mise en ligne.
Les fichiers CIN/permis sont des données personnelles sensibles : utilisez uniquement de fausses données pendant les tests. Ne mettez pas de vraies pièces d'identité dans cette version.
