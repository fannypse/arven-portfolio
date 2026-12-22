# ARVEN — Portfolio

- Site : https://fannypse.github.io/arven-portfolio/
- Édition : https://fannypse.github.io/arven-portfolio/admin/

## Modifier le site
Ouvre la page d'édition, change les textes ou dépose tes photos, puis clique sur **Enregistrer**.
Le site se met à jour tout seul en une à deux minutes (suivi dans l'onglet **Actions**).

## Première connexion
1. Page d'édition → **Se connecter avec un jeton** → suis le lien vers GitHub.
2. Crée un jeton limité au dépôt `arven-portfolio`, avec la permission **Contents : Read and write**.
3. Colle-le dans la page d'édition. Le navigateur s'en souvient. Ne le partage avec personne.

## Formulaire de contact
Les messages passent par FormSubmit. Au premier envoi, FormSubmit envoie un e-mail d'activation : clique sur son lien.

## Pour les curieux
- `content/` : les textes · `static/images/` : les photos · `static/style.css` : le design
- `python3 build.py` fabrique le site dans `_site/`
