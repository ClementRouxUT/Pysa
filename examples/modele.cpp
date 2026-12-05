//----------------------------------------------------------------------------
//
// -----exemple1.cpp
//
// Intégration numérique d'un système de trois équations différentielles
// correspondant au modèle:
//
//             A --> B --> C
//
// et calcul de l'absorbance du mélange à 2 longueurs d'onde.
//
// Les concentrations de A, B et C sont représentées, respectivement, par les
// variables  ca[0][i], ca[1][i] et ca[2][i], et les absorbances par
// ca[3][i], ca[4][i].
// Dans les expressions ci-dessus, "ca" est un tableau à deux dimensions dont
// le premier indice (de ligne) est le numéro de variable et le second (de
// colonne) correspond à la variable indépendante (ici le temps).

// Le but de ce premier exemple est avant tout de se familiariser avec la
// structure du fichier modèle contenant la programmation spécifique à un
// problème donné (ce fichier-ci), sa compilation, puis l'utilisation de Sa,
// avec les fichiers de paramètres (.sac) et les données expérimentales. Ainsi,
// la plupart des commentaires sont mis point par point dans le programme
// lui-même.

// Le fichier expérimental (exemple1.exp) contient en réalité des données
// générées par simulation du modèle ci-dessus, avec adjonction de bruit.
// De telles simulations peuvent servir à tester le pouvoir discriminant d'un
// modèle, ou la capacité à extraire des paramètres. C'est afin de pouvoir
// générer de telles données que le calcul s'achève ici (fin de la fonction
// fappel) par la possibilité d'ajouter du bruit aux variables simulées (en
// activant flag[2], voir ci-dessous).

// L'utilisation des commutateurs (flag[0 à 9]) est également illustrée. Les
// commutateurs ont pour but de pouvoir faire fonctionner le programme avec
// plusieurs options. Pour pouvoir les utiliser, il faut d'abord les "activer"
// en mettant un texte non vide dans la variable flag_text[x] correspondante
// (voir la fonction identification). Ce texte sera le message-bulle qui
// s'affichera lorsque le curseur de la souris passera sur la case associée.
// Il faut ensuite écrire les instructions de programme désirées, en général dans
// une structure "if" testant la valeur, vrai ou faux, de flag[x] suivant que sa
// case est cochée ou non (voir les 3 utilisations dans la fonction fappel).

// Deux fichiers de paramètres sont fournis :
// 1- exemple1.sac : contient les paramètres ayant servi à la simulation. On
// devrait donc les retrouver par ajustement en partant de valeurs différentes.
// 2- exemple1RS.sac : contient des paramètres absolument quelconques, mais des
// limites min et max correctes pour utiliser le Recuit Simulé.

// Fichier expérimental : exemple1.exp
// Noter que certaines valeurs ont été volontairement enlevées dans ce fichier
// expérimental, pour montrer que l'incrément de la variable indépendante (ici
// le temps) n'a nullement besoin d'être constant.
//----------------------------------------------------------------------------

//----- Ne pas modifier :

#include	"global.h"

// Ce fichier d'en-tête (SAxx\Sources\global.h) contient les déclarations
// des variables globales, accessibles depuis n'importe quel module. Il ne faut 
// pas le modifier, mais il faut obligatoirement l'inclure comme ci-dessus.

// SAxx\Modeles\sadim.h contient les dimensions des tableaux qui peuvent, elles,
// être éventuellement modifiées. Il faut alors tout recompiler.
//----------------------------------------------------------------------------

// -1- Identification
// Cette fonction est obligatoire. elle est exécutée au lancement du programme Sa.

//----- Personnaliser :
void Identification(Modele& modele)
{
   modele.Fichier = String(__FILE__);
   modele.Version = String(__DATE__) + String("  ") + String(__TIME__);
   modele.Auteur = "DL";          // Auteur (facultatif)
   nom_syst = "exemple1";         // nom du modŠle (recommand‚, pas d'espace)
   n_diff = 5;                    // nombre d'équations différentielles
   first_var = 0;                 // numéro 1ère variable à intégrer

   //----- messages d'aide des commutateurs (facultatif) :
   // par défaut, tous les flag_text[i] sont vides. Il faut leur affecter
   // un texte pour que les flag[i] correspondants soient utilisables.
   flag_text[0] = "ON : paramètres tous positifs";
   flag_text[1] = "ON : pas d'intégration numérique";
   flag_text[2] = "ON : bruitage des absorbances (variables 1,2 et3)";
}
//----------------------------------------------------------------------------

// -2- Déclarations

//----- Déclarations des fonctions externes utilisées ici :
// "extern" parce que ces fonctions, qui font partie de Sa, sont définies
// dans d'autres fichiers.

extern void srkvi (int nvar, double calc[][NPT], double indep[], int npt,
            double h0, double eps, int iset, int iy, int hcompt[], double cmin);

//extern void bruit (int k, double d);  //  k : numéro de la variable à bruiter
                                      //  d : amplitude absolue du bruit

//----- Déclarations des fonctions personnalisées, définies plus bas :
// le corps de ces fonctions est défini ci-dessous par l'utilisateur, mais
// leur format (nombre et nature des arguments) est imposé parce
// qu'elles seront appelées par l'ensemble de Sa.

void fappel();
void eqdiff(double x, double *y, double *dy);


//----------------------------------------------------------------------------

// -3- Système d'équations

//----- Ici, systéme d'équations différentielles, qui sera appelé par l'intégrateur srkvi :
// ATTENTION ! Au niveau global (ca[*][]), les variables à intégrer numériquement
// doivent seulement avoir des indices consécutifs . Dans eqdiff() elles doivent
// être désignées dans le même ordre mais, de plus, avec des indices commencant
// obligatoirement à zéro.
// Ici, y[0], y[1] (et y[2], non utilisé) correspondent à ca[0][x], ca[1][x] et
// ca[2][x]. dy[0], dy[1] et dy[2] sont leurs dérivées respectives.
// p[0] et p[1] sont les constantes de vitesse.
// r0 et r1 sont des variables strictement locales à la fonction "eqdiff"

void eqdiff(double x, double *y, double *dy)
{
   double r0, r1, r2, r3, r4;               // déclaration de variables locales à la fonction




r0 = p[0]*y[0]*y[0];              // A --> B
r1 = p[1]*y[1];
r2 = p[2]*y[2]*y[1];              // B --> C
r3 = p[3]*y[3]*y[0];
r4 = p[4]*y[1]*y[2];

   dy[0] = - 2*r0+ 2*r1;             // SO2
   dy[1] = r0 - r1 - r2 + r3 - r4;   // (SO2)2
   dy[2] = -r2 + r3 - r4;            // 13
   dy[3] = r2 - r3;                  // 14
   dy[4] = r4;                       //15
}
//----------------------------------------------------------------------------

// -4- Définition du calcul complet

//----- appel de tous les éléments successifs de calcul du modèle:

void fappel()
{
   // Cette boucle rendra tous les paramètres positifs avant tout calcul, lorsque
   // flag[0] sera mis à VRAI (facultatif, mais très utile) :
   if (flag[0])
   {
      for (int i = 0; i < np; i++)  // np : nombre total de paramètres (global.h)
         p[i] = fabs(p[i]);
   }

   // appel de l'intégrateur numérique. Il ne sera pas appelé si flag[1] est VRAI,
   // permettant d'ajuster des paramètres, par exemple des coefficients d'absorption,
   // qui n'interviennent pas dans l'intégration, sans faire de calculs inutiles. Cette
   // utilisation d'un flag ici est donnée juste pour en illustrer les possibilités,
   // mais le point important est l'appel de l'intégrateur srkvi, avec les paramètres
   // n_diff, first_var, iset, jacob et c_min initialisés ci-dessus.
   // Noter qu'on pourrait écrire directement, mais de façon moins lisible :
   //     srkvi (3, &ca[0], ind, npt, h0, tol, 2, 1, h_compt, 1e-8)
   if (flag[1] == false)
      srkvi(n_diff, &ca[first_var], ind, npt, h0, tol, iset, jacob, h_compt, c_min);

  
   // Bruitage éventuel des variables 3 et 4, si flag[2] est VRAI:
   if (flag[2])
  {
 			          // p[8] est l'amplitude (absolue) du bruit
     bruit(1, p[11]);
     bruit(2, p[11]);
     bruit(3, p[11]);

   }
}
//----------------------------------------------------------------------------


