hep-ph/***FTUAM-21-xx IFT-UAM/CSIC-21-96

Generalized Kerr-Schild gauge.

Enrique Álvarez and Jesús Anero.

Departamento de Física Teórica and Instituto de Física Teórica, IFT-UAM/CSIC,

Universidad Autónoma de Madrid, Cantoblanco, 28049, Madrid, Spain

E-mail: enrique.alvarez@uam.es and jesusanero@gmail.com

## Abstract

The Kerr-Schild gauge is generalized to the case that the vector generating the deformation is not null. Contrary to naive expectations, this vector generates a finite expansion for the curvature tensor. We prove a theorem on the conditions for the deformed metric being Ricci flat, namely that the deformation vector must be irrotational (then geodesic) in the background spacetime.

## 1 Introduction

One of the main problems in General Relativity is the non-linearity of the field equations, which means that the linear combination of solutions is not necessarily a solution, even at the free level. Given two Ricci flat metrics

$$
R_{\alpha\beta}[g^{(1)}_{\mu\nu}]=R_{\alpha\beta}[g^{(2)}_{\mu\nu}]=0 \tag{1}
$$

the sum is not Ricci flat anymore

$$
R_{\alpha\beta}[g^{(1)}_{\mu\nu}+g^{(2)}_{\mu\nu}]\neq 0 \tag{2}
$$

this non-linearity can be traced back the nonlinearity of the connection

$$
\Gamma^{\lambda}_{\alpha\beta}\left[g^{(1)}_{\mu\nu}+g^{(2)}_{\mu\nu}\right]\neq\Gamma^{\lambda}_{\alpha\beta}\left[g^{(1)}_{\mu\nu}\right]+\Gamma^{\lambda}_{\alpha\beta}\left[g^{(2)}_{\mu\nu}\right] \tag{3}
$$

it is true that even if the connection were additive, the Ricci tensor would not share this property; but it seems a necessary step in the good direction. The main technical problem here is the non additivity of the inverse of a sum of matrices

$$
(g^{(1)}_{\mu\nu}+g^{(2)}_{\mu\nu})^{-1}\neq(g^{(1)}_{\mu\nu})^{-1}+(g^{(2)}_{\mu\nu})^{-1} \tag{4}
$$

Let us examine this fact in more detail trying to discover exceptions to it; that is, situations where the expansion of the inverse matrix terminates. To be specific, when doing perturbation theory around a background gravitational field $\bar{g}_{\mu\nu}$

$$
g_{\mu\nu}=\bar{g}_{\mu\nu}+\kappa h_{\mu\nu} \tag{5}
$$

the first step in the computation is to calculate the inverse metric, $g^{\mu\nu}$. This is only possible as an infinite power series, namely

$$
g^{\mu\nu}=\bar{g}^{\mu\nu}-\kappa h^{\mu\nu}+\kappa^{2}h_{\penalty\ \tau}^{\mu}h^{\tau\nu}+\mathcal{O}(h^{2}) \tag{6}
$$

let us note that indices are raised with the $\bar{g}_{\mu\nu}$ metric, there is no closed formula in the general case. The same thing happens with the determinant of the metric.

A clever way out is the Kerr-Schild gauge [1, 6, 3, 4]

$$
g^{\mu\nu}=\bar{g}^{\mu\nu}-\kappa h^{\mu\nu} \tag{7}
$$

where the deformation obeys

$$
\displaystyle h_{\mu\lambda}h^{\lambda\nu}=0
$$

$$
\displaystyle h^{\lambda}_{\lambda}=0 \tag{8}
$$

these equations imply that

$$
h_{\alpha\beta}=l_{\alpha}l_{\beta} \tag{9}
$$

with $l_{\alpha}$ a null vector, $l^{2}=0$. In this case the Ricci tensor can be written as

$$
R_{\mu\nu}=\bar{R}_{\mu\nu}+R_{\mu\nu}^{\text{\tiny{(1)}}}+R_{\mu\nu}^{\text{\tiny{(2)}}}+R_{\mu\nu}^{\text{\tiny{(3)}}} \tag{10}
$$

where

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(1)}}}=\frac{\kappa}{2}\left[\bar{\nabla}_{\lambda}\bar{\nabla}_{\mu}h_{\nu}^{\penalty\ \lambda}+\bar{\nabla}_{\lambda}\bar{\nabla}_{\nu}h_{\mu}^{\penalty\ \lambda}-\bar{\Box}h_{\mu\nu}\right]
$$

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(2)}}}=\frac{\kappa^{2}}{2}\Big[\bar{\nabla}_{\sigma}\left[h^{\sigma\rho}\bar{\nabla}_{\rho}h_{\mu\nu}\right]-\bar{\nabla}_{\sigma}h_{\mu}^{\penalty\ \rho}\bar{\nabla}_{\rho}h_{\nu}^{\penalty\ \sigma}+\bar{\nabla}^{\rho}h_{\mu}^{\penalty\ \sigma}\bar{\nabla}_{\rho}h_{\nu\sigma}-\frac{1}{2}\bar{\nabla}_{\mu}h_{\rho\sigma}\bar{\nabla}_{\nu}h^{\rho\sigma}\Big]
$$

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(3)}}}=-\frac{\kappa^{3}}{2}h^{\rho\sigma}\bar{\nabla}_{\rho}h_{\mu\lambda}\bar{\nabla}_{\sigma}h_{\nu}^{\penalty\ \lambda} \tag{11}
$$

The first term is essentially the Fierz-Pauli [5] equation for traceless spin 2 particles in flat space. Hereinafter we will use

$$
FP_{\mu\nu}\equiv\frac{1}{2}\left[\bar{\nabla}_{\lambda}\bar{\nabla}_{\mu}h_{\nu}^{\penalty\ \lambda}+\bar{\nabla}_{\lambda}\bar{\nabla}_{\nu}h_{\mu}^{\penalty\ \lambda}-\bar{\Box}h_{\mu\nu}\right] \tag{12}
$$

in the references it was proved that

$$
\{R_{\mu\nu}^{\text{\tiny{(1)}}}=0\}\Longrightarrow\{R_{\mu\nu}^{\text{\tiny{(2)}}}+R_{\mu\nu}^{\text{\tiny{(3)}}}=0\} \tag{13}
$$

This means that when the deformation $h_{\mu\nu}$ obeys the Fierz-Pauli equation [5] (please remember that $h^{\lambda}_{\lambda}=0$) then

$$
R_{\mu\nu}^{\text{\tiny{(1)}}}=\kappa FP_{\mu\nu}=0 \tag{14}
$$

implies

$$
R_{\mu\nu}=\bar{R}_{\mu\nu} \tag{15}
$$

In the next section, we will present a completely different alternative.

## 2 The non null Kerr-Schild gauge

In the present work we would like to generalize a little bit this setup by assuming a finite expansion for the inverse metric in terms of a parameter $\xi$

$$
g^{\mu\nu}=\bar{g}^{\mu\nu}+\xi\kappa h^{\mu\nu} \tag{16}
$$

where $\xi$ is an arbitrary constant. In fact we will be able to get $g_{\mu\lambda}g^{\nu\lambda}=\delta_{\mu}^{\nu}$ provided

$$
\displaystyle\kappa h_{\mu\alpha}\bar{g}^{\alpha\beta}h_{\beta\nu}=-\left(1+\frac{1}{\xi}\right)h_{\mu\nu}
$$

$$
\displaystyle\kappa\bar{g}^{\alpha\beta}h_{\alpha\beta}=-\left(1+\frac{1}{\xi}\right) \tag{17}
$$

this idea was initially proposed in the paper [Gurses:2018ckx].

On the other hand, the determinant $g$, with the matrix determinant lemma [7], is related to the background determinant $\bar{g}$

$$
g=\bar{g}(1+\kappa\bar{g}^{\mu\nu}h_{\mu\nu})=-\frac{1}{\xi}\bar{g} \tag{18}
$$

note, if $\xi>0$, we can change the signature of the metric.

It is easy to check that there is also a relationship between the determinant of the deformation $h_{\mu\nu}$ and the determinant of the background metric $\bar{g}_{\mu\nu}$

$$
\kappa^{4}h^{2}=\left(1+\frac{1}{\xi}\right)^{4}\bar{g}h \tag{19}
$$

there are two solutions. Either $h=0$, or else

$$
h=\frac{1}{\kappa^{4}}\left(1+\frac{1}{\xi}\right)^{4}\,\bar{g} \tag{20}
$$

but this corresponds with a rescaling of the metric

$$
h_{\mu\nu}=-\frac{1}{\kappa}\left(1+\frac{1}{\xi}\right)\bar{g}_{\mu\nu} \tag{21}
$$

and the total metric is

$$
g_{\mu\nu}=-\frac{1}{\xi}\bar{g}_{\mu\nu} \tag{22}
$$

Forgetting about this trivial rescaling, we will concentrate on the case $h=0$. This means that the matrix $h$ has got rank $r\leq 3$. Therefore, the condition (17) has three different solutions. Let us concentrate in the simplest, namely $r=1$, which corresponds to

$$
h_{\mu\nu}=\kappa A_{\mu}A_{\nu} \tag{23}
$$

There is a three-dimensional subspace of zero modes, defined by the condition

$$
A_{\mu}n_{i}^{\mu}=0\quad i=1,2,3 \tag{24}
$$

the condition (17) is fulfilled as long as

$$
\bar{g}^{\alpha\beta}A_{\alpha}A_{\beta}=A^{\lambda}A_{\lambda}=-\frac{1}{\kappa^{2}}\left(1+\frac{1}{\xi}\right) \tag{25}
$$

in conclusion the metric reads

$$
g_{\mu\nu}=\bar{g}_{\mu\nu}+\kappa^{2}A_{\mu}A_{\nu} \tag{26}
$$

and the inverse of the metric

$$
g^{\mu\nu}=\bar{g}^{\mu\nu}+\xi\kappa^{2}A^{\mu}A^{\nu} \tag{27}
$$

in particular the determinant

$$
g=\left(1+\kappa^{2}A^{\lambda}A_{\lambda}\right)\bar{g} \tag{28}
$$

This shows that for $\kappa^{2}A^{2}+1>0$ (that is, for timelike or null vector fields, and even for spacelike ones with $\kappa^{2}A^{2}>-1$) both $g$ and $\bar{g}$ have got the same sign; whereas for $\kappa^{2}A^{2}-1<0$ they have opposite sign: there is a change from a Euclidean (Riemannian) metric to a Lorentzian (Pseudo-Riemannian) one.

Next we will study the expression of the Ricci tensor, its properties when applying the condition (25), and conclude with an illustrative example.

First, the connection of the metric (16) is

$$
\Gamma^{\lambda}_{\mu\nu}=\bar{\Gamma}^{\lambda}_{\mu\nu}+C^{\lambda}_{\mu\nu} \tag{29}
$$

where

$$
\displaystyle C^{\lambda}_{\mu\nu}=\frac{\kappa^{2}}{2}\left[A_{\mu}\bar{\nabla}_{\nu}A^{\lambda}-\xi A^{\lambda}\bar{\nabla}_{\nu}A_{\mu}+A_{\nu}\bar{\nabla}_{\mu}A^{\lambda}-\xi A^{\lambda}\bar{\nabla}_{\mu}A_{\nu}-\bar{\nabla}^{\lambda}(A_{\mu}A_{\nu})-\xi\kappa^{2}A^{\lambda}A^{\tau}\bar{\nabla}_{\tau}(A_{\mu}A_{\nu})\right]
$$

with $C^{\lambda}_{\lambda\mu}=0$ The Ricci tensor of the deformed metric is

$$
R_{\mu\nu}=\bar{R}_{\mu\nu}+R_{\mu\nu}^{\text{\tiny{(1)}}}+R_{\mu\nu}^{\text{\tiny{(2)}}}+R_{\mu\nu}^{\text{\tiny{(3)}}} \tag{31}
$$

where to be specific,

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(1)}}} \displaystyle=\frac{\kappa^{2}}{2}\Big[FP_{\mu\nu}-(1+\xi)\left[\bar{\nabla}_{\lambda}[A^{\lambda}\bar{\nabla}_{\mu}A_{\nu}]+\bar{\nabla}_{\lambda}[A^{\lambda}\bar{\nabla}_{\nu}A_{\mu}]-\bar{\nabla}_{\lambda}A_{\mu}\bar{\nabla}^{\lambda}A_{\nu}+\bar{\nabla}_{\mu}A^{\lambda}\bar{\nabla}_{\nu}A_{\lambda}\right]\Big]
$$

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(2)}}} \displaystyle=\frac{\kappa^{4}}{2}\Big[A_{\mu}A_{\nu}\left(\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\alpha}A^{\beta}-\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\beta}A^{\alpha}\right)-\xi A^{\alpha}\bar{\nabla}_{\alpha}(A_{\mu}A_{\nu})\bar{\nabla}_{\beta}A^{\beta}-
$$

$$
\displaystyle-\xi A^{\alpha}A^{\beta}\left(A_{\mu}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A_{\nu}+A_{\nu}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A_{\mu}+\bar{\nabla}_{\alpha}A_{\mu}\bar{\nabla}_{\beta}A_{\nu}\right)\Big]
$$

$$
\displaystyle R_{\mu\nu}^{\text{\tiny{(3)}}} \displaystyle=\xi\frac{\kappa^{6}}{2}A_{\mu}A_{\nu}A^{\alpha}A^{\beta}\bar{\nabla}_{\alpha}A^{\lambda}\bar{\nabla}_{\beta}A_{\lambda} \tag{32}
$$

It is easy to see that now, as opposed to what happens in the null case, FP is not enough to map Ricci flat spaces into Ricci flat spaces.

$$
\{R_{\mu\nu}^{\text{\tiny{(1)}}}=0\}\nRightarrow\{R_{\mu\nu}^{\text{\tiny{(2)}}}+R_{\mu\nu}^{\text{\tiny{(3)}}}=0\} \tag{33}
$$

then in general

$$
R_{\mu\nu}\neq\bar{R}_{\mu\nu} \tag{34}
$$

We shall present an explicit example of this fact in a moment. Start with the Euclidean metric

$$
\text{d}s^{2}=-2\text{d}t\text{d}z-2\text{d}x\text{d}y \tag{35}
$$

with $\bar{R}_{\mu\nu}=0$. Add the deformation

$$
h_{\mu\nu}=\begin{pmatrix}\frac{(\chi-2C_{1}h_{2}[t])^{2}}{4C^{2}_{3}}&\frac{C_{1}(\chi-2C_{1}h_{2}[t])}{2C_{3}}&\frac{h_{2}[t](\chi-2C_{1}h_{2}[t])}{2C_{3}}&\frac{1}{2}\left(\chi-2C_{1}h_{2}[t]\right)\\
\frac{C_{1}(\chi-2C_{1}h_{2}[t])}{2C_{3}}&C_{1}^{2}&C_{1}h_{2}[t]&C_{1}C_{3}\\
\frac{h_{2}[t](\chi-2C_{1}h_{2}[t])}{2C_{3}}&C_{1}h_{2}[t]&h_{2}^{2}[t]&h_{2}[t]C_{3}\\
\frac{1}{2}\left(\chi-C_{1}h_{2}[t]\right)&C_{1}C_{3}&h_{2}[t]C_{3}&C_{3}^{2}\end{pmatrix} \tag{36}
$$

where the function $h_{2}[t]$ has the property $h_{2}^{\prime\prime}[t]=0$ and $\chi\equiv 1+\frac{1}{\xi}$. This deformation $h_{\mu\nu}$ obeys the Fierz-Pauli equation

$$
FP_{\mu\nu}=0 \tag{37}
$$

The total metric, with signature $g=1-\chi$

$$
\displaystyle\text{d}s^{2}=-2\text{d}t\text{d}z-2\text{d}x\text{d}y+\left[\frac{\chi-2C_{1}h_{2}[t]}{2C_{3}}\text{d}t+C_{1}\text{d}x+h_{2}[t]\text{d}y+C_{3}\text{d}z\right]^{2} \tag{38}
$$

is not Ricci flat , however

$$
R_{\mu\nu}=\frac{(h_{2}^{\prime}[t])^{2}}{2-2\chi}\begin{pmatrix}C_{1}^{2}&0&-C_{1}C_{3}&0\\
0&0&0&0\\
-C_{1}C_{3}&0&C_{3}^{2}&0\\
0&0&0&0\end{pmatrix} \tag{39}
$$

A natural question to ask at this moment is the following. What are the conditions that the deformation must obey (we already know that it is not true in general) in order to keep Ricci flatness? In particular this would hold true whenever

$$
R_{\mu\nu}=\bar{R}_{\mu\nu} \tag{40}
$$

We will answer this question in the next section.

## 3 The general deformation that obeys $R_{\mu\nu}=\bar{R}_{\mu\nu}$

In this section we want to obtain the necessary conditions that a deformation must fulfill in order for it to map vacuum solutions into vacuum solutions. Let us start with the necessary but not sufficient condition that the scalar curvature be invariant $R=\bar{R}$. In fact,

$$
\displaystyle R=\bar{R}-\kappa^{2}\xi\left[\bar{\nabla}_{\alpha}A^{\alpha}\bar{\nabla}_{\beta}A^{\beta}+A^{\alpha}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A^{\beta}+A^{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}_{\alpha}A^{\beta}-A^{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}^{\beta}A^{\alpha}\right]+
$$

$$
\displaystyle+\frac{\kappa^{2}}{2}(-1+\xi)\left[\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\alpha}A^{\beta}-\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\beta}A^{\alpha}\right]-\xi\frac{\kappa^{4}}{2}A^{\mu}A^{\nu}\bar{\nabla}_{\mu}A_{\lambda}\bar{\nabla}_{\nu}A^{\lambda} \tag{41}
$$

Assume that the perturbation satisfies the Fierz-Pauli equation

$$
FP_{\mu\nu}\equiv\frac{1}{2}\left[\bar{\nabla}_{\lambda}\bar{\nabla}_{\mu}(A_{\nu}A^{\lambda})+\bar{\nabla}_{\lambda}\bar{\nabla}_{\nu}(A_{\mu}A^{\lambda})-\bar{\Box}(A_{\mu}A_{\nu})\right]=0 \tag{42}
$$

multiplying with $A_{\mu}A_{\nu}$

$$
A_{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}^{\beta}A^{\alpha}-A_{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}^{\alpha}A^{\beta}=\frac{\xi}{1+\xi}\kappa^{2}A^{\mu}A^{\nu}\bar{\nabla}_{\mu}A_{\lambda}\bar{\nabla}_{\nu}A^{\lambda} \tag{43}
$$

taking the trace, that is, multiplying with $\bar{g}^{\mu\nu}$

$$
\bar{\nabla}_{\alpha}A^{\alpha}\bar{\nabla}_{\beta}A^{\beta}+A^{\alpha}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A^{\beta}+A^{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}_{\alpha}A^{\beta}-A_{\alpha}\bar{\nabla}_{\beta}\bar{\nabla}^{\beta}A^{\alpha}+\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\beta}A^{\alpha}-\bar{\nabla}_{\alpha}A_{\beta}\bar{\nabla}^{\alpha}A^{\beta}=0 \tag{44}
$$

plugging inside the scalar of curvature both results we learn that

$$
R=\bar{R}+\frac{\kappa^{2}}{2}(1+\xi)\bar{\nabla}_{\alpha}\left[A^{\beta}\bar{\nabla}_{\beta}A^{\alpha}\right] \tag{45}
$$

This means that in order to have $R=\bar{R}$, we have three options, either $\xi=-1$, which corresponds with the null Kerr-Schild or else

$$
\dot{A}_{\beta}\equiv A^{\alpha}\bar{\nabla}_{\alpha}A_{\beta}=0 \tag{46}
$$

or finally the third possibility,

$$
\dot{A}_{\beta}=\phi A_{\beta}\hskip 28.45274pt\text{with}\hskip 28.45274pt\bar{\nabla}_{\alpha}A^{\alpha}=0 \tag{47}
$$

Let us study the new conditions in turn.

### 3.1 The first condition $\dot{A}_{\beta}=0$ (vanishing rotation).

To begin with, automatically $R_{\mu\nu}^{\text{\tiny{(3)}}}=0$, and our previous analysis of the FP equation imply that

$$
\bar{\nabla}_{\beta}A_{\alpha}\bar{\nabla}^{\beta}A^{\alpha}-\bar{\nabla}_{\beta}A_{\alpha}\bar{\nabla}^{\alpha}A^{\beta}=0 \tag{48}
$$

This means that either

$$
\bar{\nabla}_{\beta}A_{\alpha}=0 \tag{49}
$$

(in which case the deformed spacetime is automatically Ricci flat) or else

$$
\bar{\nabla}_{\mu}A_{\nu}=\bar{\nabla}_{\nu}A_{\mu} \tag{50}
$$

This means that the flow induced by $A_{\mu}$ is irrotational, and in fact geodesic (because $A^{2}$ is constant). Then

$$
R_{\mu\nu}^{\text{\tiny{(1)}}}=\frac{\kappa^{2}}{2}\Big[FP_{\mu\nu}-(1+\xi)\left[\bar{\nabla}_{\lambda}[A^{\lambda}\bar{\nabla}_{\mu}A_{\nu}]+\bar{\nabla}_{\lambda}[A^{\lambda}\bar{\nabla}_{\nu}A_{\mu}]\right]\Big]=-\xi\frac{\kappa^{2}}{2}FP_{\mu\nu}=0 \tag{51}
$$

as well as

$$
R_{\mu\nu}^{\text{\tiny{(2)}}}=-\xi\frac{\kappa^{4}}{2}A^{\alpha}A^{\beta}\left(A_{\mu}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A_{\nu}+A_{\nu}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}A_{\mu}\right)=-\xi\frac{\kappa^{4}}{2}A^{\alpha}A^{\beta}\bar{\nabla}_{\alpha}\bar{\nabla}_{\beta}(A_{\mu}A_{\nu})=0 \tag{52}
$$

to conclude

$$
FP_{\mu\nu}=0\hskip 5.69046pt\text{with}\hskip 5.69046pt\bar{\nabla}_{\alpha}A_{\beta}=\bar{\nabla}_{\beta}A_{\alpha}\Rightarrow R_{\mu\nu}=\bar{R}_{\mu\nu} \tag{53}
$$

this means that whenever the deformation is irrotational, it maintains Ricci flatness.

### 3.2 The second alternative $\dot{A}_{\beta}=\phi A_{\beta}$ plus $\bar{\nabla}_{\mu}A^{\mu}=0$

This is even simpler. Given the fact that $\overline{\nabla}_{\mu}A^{2}=0$ the acceleration is orthogonal to the deformation

$$
\dot{A}_{\mu}A^{\mu}=0 \tag{54}
$$

Then $\phi=0$ for any non-null deformation, and we are back on the previous case.

## 4 Some examples.

Let us now consider some examples.

### 4.1 Schwarzschild

Consider first the background $\bar{g}_{\mu\nu}$

$$
\text{d}s^{2}=\left(1-\frac{r_{s}}{r}\right)\text{d}t^{2}-\frac{1}{\left(1-\frac{r_{s}}{r}\right)}\text{d}r^{2}-r^{2}\left(\text{d}\theta^{2}+\sin^{2}{\theta}\text{d}\phi^{2}\right) \tag{55}
$$

It is not difficult to show that there is a unique deformation of the form

$$
\kappa A_{\mu}=\left(f[r],g[r],0,0\right) \tag{56}
$$

that obeys the conditions of our theorem namely

$$
\kappa A_{\mu}=\left(\sqrt{-1-\frac{1}{\xi}},-\frac{1}{1-\frac{r_{s}}{r}}\sqrt{-\left(1+\frac{1}{\xi}\right)\frac{r_{s}}{r}},0,0\right) \tag{57}
$$

The total metric reads

$$
g_{\mu\nu}=\begin{pmatrix}-\frac{1}{\xi}-\frac{r_{s}}{r}&\left(1+\frac{1}{\xi}\right)^{2}\frac{\sqrt{rr_{s}}}{r-r_{s}}&0&0\\
\left(1+\frac{1}{\xi}\right)^{2}\frac{\sqrt{rr_{s}}}{r-r_{s}}&-\frac{r\left(r+\frac{r_{s}}{\xi}\right)}{(r-r_{s})^{2}}&0&0\\
0&0&-r^{2}&0\\
0&0&0&-r^{2}\sin^{2}\theta\end{pmatrix} \tag{58}
$$

Its curvature invariants are

$$
\displaystyle R=0
$$

$$
\displaystyle R_{\mu\nu}R^{\mu\nu}=0
$$

$$
\displaystyle R_{\mu\nu\rho\sigma}R^{\mu\nu\rho\sigma}=\xi^{2}\frac{12r_{s}^{2}}{r^{6}} \tag{59}
$$

The asymptotic limit of $r\rightarrow\infty$, we have $g_{\mu\nu}=\left(-\frac{1}{\xi},-1,-1,-1\right)$. Note that the value $\xi=-1$ corresponds to lightlike vectors already considered in [1].

### 4.2 pp-waves

Consider instead pp-waves as our background

$$
\text{d}s^{2}=2\text{d}u\text{d}v-H[u]\text{d}u^{2}-\text{d}x^{2}-\text{d}y^{2} \tag{60}
$$

This metric is known to be Ricci flat.

Let us consider the geodesic deformation

$$
\kappa A_{\mu}=\left(0,0,\frac{\sqrt{2}f[u]}{\sqrt{f^{2}[u]+g^{2}[u]}},\frac{\sqrt{2}g[u]}{\sqrt{f^{2}[u]+g^{2}[u]}}\right) \tag{61}
$$

in this case

$$
\kappa^{2}\bar{g}^{\alpha\beta}A_{\alpha}A_{\beta}=-2 \tag{62}
$$

this deformation satisfies the Fierz-Pauli equation , but the total metric

$$
\text{d}s^{2}=2\text{d}u\text{d}v-H[u]\text{d}u^{2}-\text{d}x^{2}-\text{d}y^{2}+\left(\frac{\sqrt{2}f[u]}{\sqrt{f^{2}[u]+g^{2}[u]}}\text{d}x+\frac{\sqrt{2}g[u]}{\sqrt{f^{2}[u]+g^{2}[u]}}\text{d}y\right)^{2} \tag{63}
$$

is not Ricci flat. The non null component being

$$
R_{uu}=\frac{2}{(f^{2}[u]+g^{2}[u])^{2}}\left(f^{\prime}[u]g[u]-f[u]g^{\prime}[u]\right) \tag{64}
$$

This does not contradict our theorem, because the deformation is only irrotational whenever

$$
f^{\prime}[u]g[u]-f[u]g^{\prime}[u]=0 \tag{65}
$$

that is, the functions $f$ and $g$ are proportional, in which case the total metric is indeed Ricci flat.

## 5 Conclusions

We have generalized the usual null Kerr-Schild [3] gauge

$$
g_{\mu\nu}=\bar{g}_{\mu\nu}+\kappa^{2}A_{\mu}A_{\nu} \tag{66}
$$

with $A^{2}=0$, to the non null case, allowing any value for $A^{2}$. This needs to assume that the inverse metric is given by

$$
g^{\mu\nu}=\bar{g}^{\mu\nu}+\xi\kappa^{2}A^{\mu}A^{\nu} \tag{67}
$$

where

$$
A^{\lambda}A_{\lambda}=-\frac{1}{\kappa^{2}}\left(1+\frac{1}{\xi}\right) \tag{68}
$$

The curvature tensor is now given by a finite sum of terms, but in contraposition to the null case, however, the said Fierz-Pauli equation is not enough to map Ricci flat spaces amongst themselves.

We have been able to prove a theorem however, that states that when the deformation is irrotational (which implies that it is also geodesic, because $A^{2}$ is constant) with respect to the background metric, that is when

$$
\overline{\nabla}_{\mu}A_{\nu}=\overline{\nabla}_{\nu}A_{\mu} \tag{69}
$$

then the Ricci tensor is fully determined by its linear piece, so that if the deformation obeys the the Fierz-Pauli equation then the Ricci tensor is invariant. This obviously means that whenever the background spacetime is Ricci flat, so is the deformed one.

$$
\bar{R}_{\mu\nu}=R_{\mu\nu} \tag{70}
$$

Given a Ricci flat background seed metric any irrotational deformation will lead to a different spacetime, also Ricci flat. An amusing thing is the following. If we start with a constant curvature background metric, id est

$$
\overline{R}_{\mu\nu}={1\over 4}\,\overline{R}\overline{g}_{\mu\nu} \tag{71}
$$

then the deformed metric obeys

$$
R_{\mu\nu}=\overline{R}_{\mu\nu}={1\over 4}\,\overline{R}\overline{g}_{\mu\nu}={1\over 4}\overline{R}\,\left(g_{\mu\nu}-\kappa^{2}A_{\mu}A_{\nu}\right) \tag{72}
$$

which corresponds to an (albeit strange) perfect fluid as a source.

It is likely that some of these ideas are also useful in the double copy [6] framework. We are planning a systematic study of this topic in future work.

## 6 Acknowledgements

We acknowledge partial financial support by the Spanish MINECO through the Centro de excelencia Severo Ochoa Program under Grant CEX2020-001007-S funded by MCIN/AEI/10.13039/501100011033. We also acknowledge partial financial support by the Spanish Research Agency (Agencia Estatal de Investigación) through the grant PID2022-137127NB-I00 funded by MCIN/AEI/10.13039/501100011033/ FEDER, UE. All authors acknowledge the European Union’s Horizon 2020 research and innovation programme under the Marie Sklodowska-Curie grant agreement No 860881-HIDDeN and also by Grant PID2019-108892RB-I00 funded by MCIN/AEI/ 10.13039/501100011033 and by “ERDF A way of making Europe”.

## References

- [1] E. Álvarez and J. Anero, “Some consequences of the Kerr–Schild gauge,” Eur. Phys. J. C 84 (2024) no.9, 939 doi:10.1140/epjc/s10052-024-13300-9 [arXiv:2405.03289 [gr-qc]].
- [2] M. Gurses and F Gursey, “Lorentz Covariant Treatment of the Kerr-Schild Metric,” J. Math. Phys. 16 (1975), 2385 doi:10.1063/1.522480
- [3] R. P. Kerr and A. Schild, “Some algebraically degenerate solutions of Einstein’s gravitational field equations,” Proc. Symp. Appl. Math. 17 (1965), 199
- [4] Basilis Xanthopoulos, “ Exact vacuum solutions of Einstein equations for linearized solutions” J. Math. Phys. 19,(1978), 1607
- [5] M. Fierz and W. Pauli, “On relativistic wave equations for particles of arbitrary spin in an electromagnetic field,” Proc. Roy. Soc. Lond. A 173 (1939), 211-232 doi:10.1098/rspa.1939.0140
- [6] M. Gurses and B. Tekin, “Classical Double Copy: Kerr-Schild-Kundt metrics from Yang-Mills Theory,” Phys. Rev. D 98 (2018) no.12, 126017 doi:10.1103/PhysRevD.98.126017 [arXiv:1810.03411 [gr-qc]].
- [7] Harville, D. A. (1997). “ Matrix Algebra From a Statistician’s Perspective”. New York: Springer-Verlag. ISBN 0-387-94978-X.