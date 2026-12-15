# The Chow ring of the stack of plane nodal curves

## Abstract

We compute the rational Chow ring of the moduli stacks of planar smooth and at worst nodal curves of fixed degree and express it in terms of tautological classes. Along the way, we extend Vial’s results on Chow groups of Brauer-Severi varieties to $G$-equivariant settings.

## 1 Introduction

Let $\mathsf{PNC}_{d}$ (resp. $\mathsf{PSC}_{d}$) be the the moduli stack over the big étale site $\mathrm{Sch}_{\text{ét}}$ of $\mathbb{C}$-schemes whose objects over a $\mathbb{C}$-scheme $S$ are families of planar nodal (resp. smooth) curves.

*[Inline SVG figure not rendered]*

Specifically:

- $(i)$ $C\to S$ is a flat and proper morphisms such that every geometric fiber is a connected nodal (resp. smooth) curve;
- $(ii)$ $\mathsf{P}\to S$ is a Brauer–Severi scheme of relative dimension $2$;
- $(iii)$ $C\to\mathsf{P}$ is a closed embedding such that for every $s\in S$ the fiber $C_{s}\subseteq\mathbb{P}^{2}$ has degree $d$.

A morphism $(C\to\mathsf{P}\to S)\to(C^{\prime}\to\mathsf{P}^{\prime}\to S^{\prime})$ is the data of maps $S\to S^{\prime}$,$C\to C^{\prime}$ and $\mathsf{P}\to\mathsf{P}^{\prime}$ such that both squares in the diagram

*[Inline SVG figure not rendered]*

are cartesian.

In this paper, we compute the rational Chow rings[^1] $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$ and $\mathrm{CH}^{*}(\mathsf{PSC}_{d})$ for every $d\in\mathbb{Z}_{\geq 1}$. Moreover, note that there exists natural morphism

[^1]: In this paper, we work always with rational Chow groups/rings, i.e. with $\mathbb{Q}$-coefficients.

$$
\epsilon_{d}:\mathsf{PNC}_{d}\to\mathfrak{M}_{g}
$$

where $\mathfrak{M}_{g}$ is the moduli of prestable curves of arithmetic genus $g$, with

$$
g=\frac{(d-1)(d-2)}{2}.
$$

We express the pullbacks of the $\lambda$-classes and the $\delta$-class, given by the divisor of nodal curves, in terms of the generators of our presentation of $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$ and $\mathrm{CH}^{*}(\mathsf{PSC}_{d})$.

Stacks of complete intersections have already been a subject of intensive study, for example, in Benoist [[Ben12b](#ref-5), [Ben12a](#ref-4), [Ben13](#ref-6)] in Asgarli-Inchiostro [[AI19](#ref-2)].

In their work [[BGK14](#ref-7)], Berdnikov, Gorinov, and Konovalov computed the rational cohomology of the space of equations of nodal cubic and quartic plane curves, and of nodal cubic surfaces in the projective 3-space. Appendix A connects our work with theirs. As for Chow rings, Di Lorenzo [[DL23](#ref-9)] provided a general method for computing rational Chow rings for the moduli of *smooth* complete intersections in projective spaces.

In this paper, we restrict our consideration to plane curves but allow nodal singularities.

Finally, we remark that, while the Chow rings of the full moduli stacks $\mathfrak{M}_{g}$ of nodal prestable curves of fixed genus $g$ are extremely complicated, both $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$ and $\mathrm{CH}^{*}(\mathsf{PSC}_{d})$ turn out to have simple expressions.

### 1.1 Results and methods

Denote by $c_{i}\ (i=1,2,3)$ the Chern classes of the tautological bundle over $\mathrm{BGL}_{3}$. The stack $\mathrm{BGL}_{3}$ arises naturally in our construction (see Lemma 5), and consequently $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$ and $\mathrm{CH}^{*}(\mathsf{PSC}_{d})$ are algebras over $\mathrm{CH}^{*}(\mathrm{BGL}_{3})$.

###### Theorem 1.

$$
\mathrm{CH}^{*}(\mathsf{PNC}_{d})=\begin{cases}\mathbb{Q}[c_{1},c_{2}]&\quad d=1,2,\\
\mathbb{Q}[c_{1},c_{2},c_{3}]/(c_{1}^{2},c_{1}c_{2},c_{1}c_{3})&\quad d=3,\\
\mathbb{Q}[c_{1}]/(c_{1}^{4})&\quad d\geq 4.\end{cases}
$$

###### Theorem 2.

$$
\mathrm{CH}^{*}(\mathsf{PSC}_{d})=\begin{cases}\mathbb{Q}[c_{1},c_{2}]&\quad d=1,\\
\mathbb{Q}[c_{2}]&\quad d=2,\\
\mathbb{Q}&\quad d\geq 3.\end{cases}
$$

We prove the theorems in §5.2 and §4 respectively. Here we content ourselves by giving only the strategy of proof for Theorem 1 (more complicated compared to that of Theorem 2).

First, in §3.1, we realize $\mathsf{PNC}_{d}$ as an algebraic quotient stack

$$
\mathsf{PNC}_{d}\cong\Bigg[\frac{\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{node}}}{\mathrm{PGL}_{3}}\Bigg]
$$

where $V$ is the standard $\mathrm{GL}_{3}$-representation, and $\Delta_{\mathrm{node}}$ is the locus of (projective) polynomials defining a plane curve with at least one singularity that is worse than nodal. Lifting it to the affine space, we obtain $\widetilde{\Delta}_{\mathrm{node}}\subseteq\operatorname{Sym}^{d}(V^{\vee})$. The natural map

$$
\varphi_{d}:\Bigg[\frac{\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}}{\mathrm{GL}_{3}}\Bigg]\to\Bigg[\frac{\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{node}}}{\mathrm{PGL}_{3}}\Bigg] \tag{1}
$$

induces an isomorphism on the rational Chow groups (see §3.2). Finally, we compute the rational Chow ring of the source of $\varphi_{d}$ via the excision sequence

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{node}})\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\to 0
$$

where the first term along with its morphism to the second is computed by looking closely into the geometry of $\widetilde{\Delta}_{\mathrm{node}}$, a crucial input of this paper.

Namely, we consider the natural $\mathrm{GL}_{3}$-equivariant proper and surjective projection

$$
\widetilde{X}_{\mathrm{node}}=\{(\ell,F)\in\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee})|\ell\in V(F)^{\mathrm{>node}}\}\to\widetilde{\Delta}_{\mathrm{node}} \tag{2}
$$

which induces a surjection on the rational Chow groups

$$
\mathrm{CH}_{\mathrm{GL}_{3}}^{*}(\widetilde{X}_{\mathrm{node}})\to\mathrm{CH}_{\mathrm{GL}_{3}}^{*}(\widetilde{\Delta}_{\mathrm{node}}).
$$

Here for any $F\in\operatorname{Sym}^{d}(V^{\vee})$, the space $V(F)^{\mathrm{>node}}\subset\mathbb{P}^{2}$ denotes the set of singular points of $V(F)$ where the singularity is worse than a nodal singularity. Even though $\widetilde{X}_{\mathrm{node}}$ is singular, we give in Proposition 9 a geometric description of $\widetilde{X}_{\mathrm{node}}$ which allows for computing (generators of) its Chow groups in a sufficiently simple way.

We will need to compute the equivariant Chow groups of Brauer-Severi varieties in this process. Expecting it to be of independent interest, we prove a separate theorem under rather general settings, which computes for $G$ a linear algebraic group the $G$-equivariant Chow groups of $G$-equivariant Brauer-Severi varieties admitting $G$-linearized relative ample line bundles (called $G$-projective). Our theorem generalizes Vial’s results [[Via13](#ref-23)] to $G$-equivariant settings. This is given in §7.

In the end, we study in §6 how the tautological classes on $\mathfrak{M}_{g}$ are related to the generators in Theorems 1 and 2. The main theorem is as follows.

###### Theorem 3.

*For the morphism $\epsilon_{d}:\mathsf{PNC}_{d}\to\mathfrak{M}_{g}$, we have*

$$
\begin{align*}
\epsilon_{d}^{*}(\delta)\ & =-d(d-1)^{2}c_{1}. \\
\epsilon_{d}^{*}(\lambda_{1}) & =\begin{cases}-{{d}\choose{3}}c_{1}&d\geq 3,\\
0&d<3.\\
\end{cases} \\
\epsilon_{d}^{*}(\lambda_{2}) & =\begin{cases}\frac{1}{2}{{d}\choose{3}}^{2}c_{1}^{2}&d\geq 4,\\
0&d<4.\end{cases} \\
\epsilon_{d}^{*}(\lambda_{3}) & =\begin{cases}-\frac{d^{2}(d-1)(d-2)(5d^{8}-60d^{7}+305d^{6}-855d^{5}+1430d^{4}-1425d^{3}+816d^{2}-288d+216)}{6480(d-3)(d^{2}-3d+3)}c_{1}^{3}&d\geq 4,\\
0&d<4.\end{cases}
\end{align*}
$$

*Here $\delta$ is the boundary divisor class in $\mathfrak{M}_{g}$ given by nodal curves; $\lambda_{i}=c_{i}(\mathbb{E})\ (i=1,2,3)$ with $\mathbb{E}\rightarrow\mathfrak{M}_{g}$ the Hodge bundle.*

## 2 Acknowledgements

This project began as a group project at the AGNES 2023 summer school at Brown University. We thank the organizers Dan Abramovich, Melody Chan, Eric Larson, and Isabel Vogt for creating the productive research environment that led to this paper and the NSF grant DMS-2312088 for funding the conference. A special thank goes to Juliette Bruce and Hannah Larson who suggested this project, helped with discussions around the topic, and provided many useful comments. We also thank Megan Chang-Lee, Neelarnab Raha and Sara Stephens who participated at early stages of the project. Finally, we thank the referee for their careful reading of the paper and for providing several useful comments. A.C. received support from SNF-200020-182181 and SNF-P500PT-222363. X.Y. received support from ERC Consolidator Grant ROGW-864919. A.A received support from the ERC under the European Union’s Horizon 2020 research and innovation programme (grant agreement No. 756444).

## 3 Preliminaries about $\mathsf{PNC}_{d}$ and $\mathsf{PSC}_{d}$

In this section, we prepare ourselves by identifying the rational Chow rings of our moduli stacks $\mathsf{PSC}_{d}$ and $\mathsf{PNC}_{d}$ with those of certain quotients of open subschemes of affine spaces.

### 3.1 Description as quotient stacks

The next proposition provides a presentation for $\mathsf{PSC}_{d}$ and $\mathsf{PNC}_{d}$. Recall that we denote by $V$ the standard representation of $\mathrm{GL}_{3}$, so $\operatorname{Sym}^{d}(V^{\vee})$ is the affine space of degree-$d$ homogeneous polynomials on $V=\mathbb{C}^{3}$, equipped with the natural $\mathrm{GL}_{3}$-action.

###### Proposition 4.

- (i) $\mathsf{PSC}_{d}$ *is naturally isomorphic to the quotient stack*

  $$
  \Bigg[\frac{\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{sm}}}{\mathrm{PGL}_{3}}\Bigg]
  $$

  *where* $\Delta_{\mathrm{sm}}$ *is the (projective) locus of polynomials defining singular curves on* $\mathbb{P}^{2}$*.*
- (ii) $\mathsf{PNC}_{d}$ *is naturally isomorphic to the quotient stack*

  $$
  \Bigg[\frac{\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{node}}}{\mathrm{PGL}_{3}}\Bigg]
  $$

  *where* $\Delta_{\mathrm{node}}$ *is the (projective) locus of polynomials defining curves on* $\mathbb{P}^{2}$ *with at least one worse-than-nodal singularity.*

###### Proof.

We prove $(ii)$, the proof of $(i)$ is similar. We have a morphism

$$
\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{node}}\to\mathsf{PNC}_{d}
$$

given by associating to $[F:S\to\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)\smallsetminus\Delta_{\mathrm{node}}]$ the nodal curve $C=V(F)\subseteq\mathbb{P}^{2}_{S}$ over $S$, where $V(F)$ denotes the zero locus of $F$. For any object $(C\to\mathsf{P}\to S)$ in $\mathsf{PNC}_{d}$, we can find an étale covering $S^{\prime}\to S$ such that there exists an isomorphism on $S^{\prime}$ between the pullback to $S^{\prime}$ of $(C\to\mathsf{P}\to S)$ and an object of the form $(C^{\prime}\hookrightarrow\mathbb{P}^{2}_{S^{\prime}}\to S^{\prime})$. Any two of such isomorphisms differ by an element of $\mathrm{PGL}_{3}(S^{\prime})$, so the morphism at the beginning of this proof is a $\mathrm{PGL}_{3}$-torsor. The proposition follows from here.

∎

### 3.2 The stacks $\widetilde{\mathsf{PSC}}_{d}$ and $\widetilde{\mathsf{PNC}}_{d}$

In order to compute the Chow rings of $\mathsf{PSC}_{d}$ and $\mathsf{PNC}_{d}$, we introduce the variants

$$
\widetilde{\mathsf{PSC}}_{d}=\Bigg[\frac{\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}}}{\mathrm{GL}_{3}}\Bigg]\quad\mathrm{and}\quad\widetilde{\mathsf{PNC}}_{d}=\Bigg[\frac{\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}}{\mathrm{GL}_{3}}\Bigg]
$$

where again $\widetilde{\Delta}_{\mathrm{sm}}$ contains degree-$d$ polynomials defining singular curves, and $\widetilde{\Delta}_{\mathrm{node}}$ those defining curves with worse-than-nodal singularities. They are respectively liftings of $\Delta_{\mathrm{sm}}$ and $\Delta_{\mathrm{node}}$ from $\mathbb{P}\big(\operatorname{Sym}^{d}(V^{\vee})\big)$.

###### Lemma 5.

*The natural morphisms*

$$
\varphi_{d}:\ \widetilde{\mathsf{PNC}}_{d}\to\mathsf{PNC}_{d}\quad\text{ and }\quad\psi_{d}:\ \widetilde{\mathsf{PSC}}_{d}\to\mathsf{PSC}_{d}
$$

*induce isomorphisms on the rational Chow rings*

$$
\begin{align*}
\varphi_{d}^{*}: & \quad\mathrm{CH}^{*}(\mathsf{PNC}_{d})\to\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d}), \\
\psi_{d}^{*}: & \quad\mathrm{CH}^{*}(\mathsf{PSC}_{d})\to\mathrm{CH}^{*}(\widetilde{\mathsf{PSC}}_{d}).
\end{align*}
$$

###### Proof.

It is enough to observe that $\varphi_{d}$ is a $\mu_{d}$-gerbe. See [[EG98](#ref-11)] for the definition of Chow rings of Artin quotient stacks $[X/G]$. ∎

## 4 The Chow ring of $\mathsf{PSC}_{d}$

In this section, we compute $\mathrm{CH}^{*}(\mathsf{PSC}_{d})$ and prove Theorem 2. Since it is isomorphic to $\mathrm{CH}^{*}(\widetilde{\mathsf{PSC}}_{d})$ by Lemma 5, we work mostly with the latter below. The proof here is not as complicated as the one in §5, but serves as a nice prototype to start with.

By definition (see [[EG98](#ref-11), Proposition 16]), we have

$$
\mathrm{CH}^{*}(\widetilde{\mathsf{PSC}}_{d})=\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}}), \tag{3}
$$

which in turn fits in the excision sequence

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{sm}})\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}})\to 0. \tag{4}
$$

By homotopy invariance,

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))\cong\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathrm{Spec}(\mathbb{C}))=\mathrm{CH}^{*}(\mathrm{BGL}_{3})=\mathbb{Q}[c_{1},c_{2},c_{3}],
$$

with $c_{i}$ being the $i$-th Chern class of the tautological rank-$3$ bundle over $\mathrm{BGL}_{3}$.

We consider the incidence variety

*[Inline SVG figure not rendered]*

where $p_{1}$ and $q_{1}$ are respectively the restrictions of the two projections below.

*[Inline SVG figure not rendered]*

All maps that appear are $\mathrm{GL}_{3}$-equivariant.

It is not hard to see that $q_{1}$ factors as the composition of the surjection $\widetilde{q}_{1}:\widetilde{X}_{\mathrm{sm}}\rightarrow\widetilde{\Delta}_{\mathrm{sm}}$ and the closed immersion $i_{1}:\widetilde{\Delta}_{\mathrm{sm}}\rightarrow\operatorname{Sym}^{d}(V^{\vee})$, and thus $(q_{1})_{*}$ factors as the composition of the two push-forwards

$$
\quad\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{X}_{\mathrm{sm}})\twoheadrightarrow\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{sm}})\rightarrow\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})).
$$

Here the first map $(\widetilde{q}_{1})_{*}$ is surjective because we work with rational coefficients; the second map $(i_{1})_{*}$ is exactly what appears in the excision sequence (4). In order to compute $\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}})$ by (4), it suffices to understand the image of $(i_{1})_{*}$, or equivalently the image of $(q_{1})_{*}$.

Moreover, $p_{1}:\widetilde{X}_{\mathrm{sm}}\rightarrow\mathbb{P}^{2}$ is a vector bundle, as the subspace of degree-$d$ polynomials singular at any given point $\ell\in\mathbb{P}^{2}$ is determined exactly by the linear constraint $dF(\ell)=0$ for $F\in\operatorname{Sym}^{d}(V^{\vee})$. Hence, the pullback along $p_{1}$ induces an isomorphism

$$
p_{1}^{*}:\quad\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathbb{P}^{2})\xrightarrow{\sim}\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{X}_{\mathrm{sm}}).
$$

By the projective bundle formula [[EF09](#ref-10), Lemma 2.3], we have

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathbb{P}^{2})=\frac{\mathbb{Q}[c_{1},c_{2},c_{3},h]}{(h^{3}+c_{1}h^{2}+c_{2}h+c_{3})}
$$

where $c_{i}\ (i=1,2,3)$ are pulled back from $\mathrm{BGL}_{3}$, and $h=c_{1}^{\mathrm{GL}_{3}}(\mathcal{O}(1))$ for $\mathcal{O}(1)$ endowed with the natural $\mathrm{GL}_{3}$-action. Note that under such notation, all $\mathrm{GL}_{3}$-equivariant Chow groups that emerge in our consideration are modules of

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathrm{Spec}(\mathbb{C}))=\mathbb{Q}[c_{1},c_{2},c_{3}],
$$

and morphisms are $\mathbb{Q}[c_{1},c_{2},c_{3}]$-module homomorphisms.

###### Lemma 6.

*The map*

$$
r:\quad\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathbb{P}^{2})\xrightarrow{\sim}\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{X}_{\mathrm{sm}})\twoheadrightarrow\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{sm}})\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))
$$

*defined by composing $p_{1}^{*}$ and $(q_{1})_{*}=(i_{1})_{*}\circ(\widetilde{q}_{1})_{*}$, satisfies*

$$
\begin{align*}
r(1) & =-d(d-1)^{2}\cdot c_{1}, \\
r(h) & =-d(d-1)(d-2)\cdot c_{2}+d(d-1)^{2}\cdot c_{1}^{2}, \\
r(h^{2}) & =-d(d^{2}-3d+3)\cdot c_{3}+d(d-1)(2d-3)\cdot c_{1}c_{2}-d(d-1)^{2}\cdot c_{1}^{3}.
\end{align*}
$$

###### Proof.

We start from computing $r(1)=(q_{1})_{*}([\widetilde{X}_{\mathrm{sm}}])$. Recall that by definition of $q_{1}:\widetilde{X}_{\mathrm{sm}}\rightarrow\operatorname{Sym}^{d}(V^{\vee})$ as the restriction of $Q$ to $\widetilde{X}_{\mathrm{sm}}$, it admits a factorization

$$
\widetilde{X}_{\mathrm{sm}}\xhookrightarrow{j_{1}}\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee})\xrightarrow{Q}\operatorname{Sym}^{d}{V^{\vee}}
$$

(see Diagram (11) for a dictionary of all maps that have appeared so far). Moreover, $\widetilde{X}_{\mathrm{sm}}=(S_{1})^{-1}(0)\subset\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee})$ is, by definition, the zero locus of the $\mathrm{GL}_{3}$-equivariant section

$$
\begin{align*}
S_{1}:\quad\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee}) & \longrightarrow\quad\quad\quad\quad P^{*}\ \mathcal{P}^{1}(\mathcal{O}(d)) \\
(\ell,F)\quad\quad & \longmapsto\ [\text{the order-1 germ of \(F\) at \(\ell\)}]
\end{align*}
$$

where $\mathcal{P}^{1}(\mathcal{O}(d))$ is the bundle of first order principal parts of $\mathcal{O}(d)$ over $\mathbb{P}^{2}$ (see [[EH16](#ref-12), Section 7.2]). Indeed, we have that

$$
\mathcal{P}^{1}(\mathcal{O}(d))=\mathcal{O}(d-1)\otimes V^{\vee}
$$

as $\mathrm{GL}_{3}$-equivariant bundles over $\mathbb{P}^{2}$, where $\mathcal{O}(d-1)$ is endowed with the natural $\mathrm{GL}_{3}$-action (induced from the tautological action on $\mathcal{O}(-1)$) and $V^{\vee}$ is the trivial rank-3 bundle with each fiber being the dual standard representation of $\mathrm{GL}_{3}$. The isomorphism is defined by associating to the order 1 germ of $F$ at $\ell\in\mathbb{P}^{2}$ the element

$$
\sum_{i=1}^{3}\frac{\partial F}{\partial z_{i}}(\ell)\otimes z_{i},
$$

where $z_{1},z_{2},z_{3}$ are the homogeneous coordinates of $\mathbb{P}^{2}=\mathbb{P}(V)$. Here, $\mathcal{O}(d-1)_{|\ell}\ni\frac{\partial F}{\partial z_{i}}(\ell):\ell^{\otimes(d-1)}\to\mathbb{C}$ maps an element $v^{\otimes(d-1)}\in\ell^{\otimes(d-1)}$ to $\frac{\partial F}{\partial z_{i}}(v)$. The $\mathrm{GL}_{3}$-equivariance of this isomorphism follows from a direct computation based on this explicit description. Under such identification,

$$
S_{1}(\ell,F)=\left(\frac{\partial F}{\partial z_{1}}(\ell),\frac{\partial F}{\partial z_{2}}(\ell),\frac{\partial F}{\partial z_{3}}(\ell)\right)=\sum_{i=1}^{3}\frac{\partial F}{\partial z_{i}}(\ell)\otimes z_{i}
$$

As a result, $(j_{1})_{*}([\widetilde{X}_{\mathrm{sm}}])=$

$$
c_{3}^{\mathrm{GL}_{3}}(P^{*}\mathcal{O}(d-1)\otimes V^{\vee})=P^{*}\left((d-1)^{3}\cdot h^{3}-(d-1)^{2}\cdot c_{1}h^{2}+(d-1)\cdot c_{2}h-c_{3}\right), \tag{5}
$$

where $c_{3}^{\mathrm{GL}_{3}}$ denotes the $\mathrm{GL}_{3}$-equivariant Euler class (top Chern class), and thus

$$
(q_{1})_{*}([\widetilde{X}_{\mathrm{sm}}])=Q_{*}((j_{1})_{*}([\widetilde{X}_{\mathrm{sm}}]))=-d(d-1)^{2}\cdot c_{1}.
$$

Here we compute the push-forward $Q_{*}$ by first re-writing the expression in (5) into ($P^{*}$ of) a degree-$2$ polynomial of $h$ up to the relation $h^{3}+c_{1}h^{2}+c_{2}h+c_{3}=0$ in $\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathbb{P}^{2})$, and integrating along $\mathbb{P}^{2}$, which amounts to extracting the coefficient of $h^{2}$. Indeed, integrating along $\mathbb{P}^{2}$ sends $1\mapsto 0,h\mapsto 0$, and $h^{2}\mapsto 1$.

Similarly, we have

$$
\begin{align*}
r(h) & =q_{*}([\widetilde{X}_{\mathrm{sm}}]\cdot p_{1}^{*}h)=Q_{*}((c_{3}^{\mathrm{GL}_{3}}(P^{*}\mathcal{O}(d-1)\otimes V^{\vee})\cdot P^{*}h)), \\
r(h^{2}) & =q_{*}([\widetilde{X}_{\mathrm{sm}}]\cdot p_{1}^{*}h^{2})=Q_{*}((c_{3}^{\mathrm{GL}_{3}}(P^{*}\mathcal{O}(d-1)\otimes V^{\vee})\cdot P^{*}h^{2})),
\end{align*}
$$

and we obtain the second and the third formulae in the lemma again by re-writing into degree-$2$ polynomial of $h$ and extracting the coefficient of $h^{2}$. ∎

###### Proof of Theorem 2.

Indeed by the exact sequence (4), we have

$$
\mathrm{CH}^{*}(\mathsf{PSC}_{d})=\mathbb{Q}[c_{1},c_{2},c_{3}]/(r(1),r(h),r(h^{2})),
$$

and Theorem 2 follows from our computation in Lemma 6. ∎

## 5 The Chow ring of $\mathsf{PNC}_{d}$

In this section, we compute $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$ (isomorphic to $\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d})$ by Lemma 5) and prove Theorem 1, following a similar strategy as above. Recall that by definition,

$$
\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d})=\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}), \tag{6}
$$

which fits into the excision sequence

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{node}})\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\to 0. \tag{7}
$$

The first map in the sequence is the pushforward $i_{*}$ along the inclusion $i:\widetilde{\Delta}_{\mathrm{node}}\rightarrow\operatorname{Sym}^{d}(V^{\vee})$. Our proof thus amounts to computing the image of $i_{*}$.

### 5.1 The key diagram

Let $\widetilde{X}_{\mathrm{node}}$ be the incidence variety

*[Inline SVG figure not rendered]*

where for $F\in\operatorname{Sym}^{d}(V^{\vee})$, $V(F)^{\mathrm{>node}}\subset\mathbb{P}^{2}$ is the set of singular points of $V(F)$ where the singularity is worse than nodal. The maps $p_{2}$ and $q_{2}$ are respectively the restriction of $p_{1}$ and $q_{1}$ (see §4) to $\widetilde{X}_{\mathrm{node}}$, and are both proper. Same as before, $q_{2}$ admits a factorization into

$$
\widetilde{X}_{\mathrm{node}}\xlongrightarrow{\widetilde{q}_{2}}\widetilde{\Delta}_{\mathrm{node}}\xlongrightarrow{i}\operatorname{Sym}^{d}(V^{\vee})
$$

where $\widetilde{q}_{2}$ is surjective and $i$ is the closed immersion introduced above.

Set $\mathcal{K}_{d}=\operatorname{Sym}^{2}(\Omega_{\mathbb{P}^{2}})\otimes\mathcal{O}(d)$ and recall that it fits in the exact sequence of vector bundles on $\mathbb{P}^{2}$ [[EH16](#ref-12), Theorem 7.2]

$$
0\to\mathcal{K}_{d}\to\mathcal{P}^{2}(\mathcal{O}(d))\xrightarrow{f}\mathcal{P}^{1}(\mathcal{O}(d))\to 0 \tag{8}
$$

where $\mathcal{P}^{m}(\mathcal{O}(d))$ is the bundle of $m$-th order principal parts of $\mathcal{O}(d)$ on $\mathbb{P}^{2}$ for $m=1,2$. Given $\ell\in\mathbb{P}^{2}$, an element $B_{\ell}$ in the fiber of $\mathcal{K}_{d}$ at $\ell$ may be regarded as a symmetric bilinear form $B_{\ell}:T_{\ell}\mathbb{P}^{2}\times T_{\ell}\mathbb{P}^{2}\to\mathcal{O}(d)|_{\ell}$, namely the Hessian of some order-$2$ germ polynomial which vanishes at order 1. We denote by

$$
\mathbb{V}\subseteq\mathsf{Tot}(\mathcal{K}_{d})
$$

the locus of $(\ell,B_{\ell})$ where $\ell\in\mathbb{P}^{2}$ and $B_{\ell}$ is a degenerate bilinear form, and by

$$
\overline{\mathbb{V}}\subseteq\mathbb{P}(\mathcal{K}_{d})
$$

its projectivization. Note that $\mathbb{V}$ is a cone over $\overline{\mathbb{V}}$.

###### Remark 7.

*The fibers of $\psi:\mathbb{V}\rightarrow\mathbb{P}^{2}$ are all isomorphic to the locus*

$$
\left\{\mathrm{det}\begin{pmatrix}x_{1}&x_{3}\\
x_{3}&x_{2}\end{pmatrix}=x_{1}x_{2}-x_{3}^{2}=0\right\}\subseteq\mathbb{A}^{3}
$$

*of degenerate symmetric matrices. They are the affine cones of the $\mathbb{P}^{1}$-fibers of $\pi:\overline{\mathbb{V}}\rightarrow\mathbb{P}^{2}$, which are plane conics.*

###### Lemma 8.

$\overline{\mathbb{V}}$ *is smooth and $\pi:\overline{\mathbb{V}}\to\mathbb{P}^{2}$ is Brauer-Severi of relative dimension $1$.*

###### Proof.

$\overline{\mathbb{V}}\subseteq\mathbb{P}(\mathcal{K}_{d})$ can be described as the zero locus of a section of the line bundle

$$
\wedge^{2}(\Omega_{\mathbb{P}^{2}}(d))\otimes\bigg(\wedge^{2}\left(\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)\otimes T_{\mathbb{P}^{2}}\right)\bigg)^{\vee}.
$$

Here $T_{\mathbb{P}^{2}}$ and $\Omega_{\mathbb{P}^{2}}(d)$ are both pulled back from $\mathbb{P}^{2}$, and $\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)$ is the tautological bundle whose fiber over $(\ell,[B_{\ell}])\in\mathbb{P}(\mathcal{K}_{d})$ is $\mathbb{C}\langle B_{\ell}\rangle$. Namely, consider the homomorphism of vector bundles over $\mathbb{P}(\mathcal{K}_{d})$

$$
\begin{align*}
s:\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)\otimes T_{\mathbb{P}^{2}} & \to\Omega_{\mathbb{P}^{2}}(d) \\
\lambda B_{\ell}\otimes v & \mapsto\lambda B_{\ell}(v,-)
\end{align*}
$$

where $B_{\ell}(-,-)$ is regarded as a bilinear form on $T_{\mathbb{P}^{2}}$ with values in $\mathcal{O}(d)$. Then $\wedge^{2}s$ gives a section of the aforementioned line bundle, and $\overline{\mathbb{V}}=V(\wedge^{2}s)\subseteq\mathbb{P}(\mathcal{K}_{d})$ is exactly the Cartier divisor that it cuts out, because $B_{\ell}$ is degenerate if and only if $\wedge^{2}s=0$. In particular, $\overline{\mathbb{V}}$ is Cohen-Macaulay [[Vak22](#ref-22), Proposition 26.2.6]. Moreover, the fibers of $\pi:\overline{\mathbb{V}}\rightarrow\mathbb{P}^{2}$ are all isomorphic to $\mathbb{P}^{1}$, so $\pi$ is flat by miracle flatness and thus also smooth. ∎

The map $f$ in the sequence (8) is compatible with the surjective homomorphisms of vector bundles over $\mathbb{P}^{2}$

$$
\begin{align*}
S_{m}\ (m=1,2):\quad\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee}) & \longrightarrow\mathcal{P}^{m}(\mathcal{O}(d)) \\
(\ell,F)\quad\quad & \longmapsto(\ell,[\text{the \(m\)-th order germ of \(F\) at \(\ell\)}])
\end{align*}
$$

in the sense that $S_{1}=f\circ S_{2}$. By construction of the previous section, $\widetilde{X}_{\mathrm{sm}}\subseteq\mathbb{P}^{2}\times\operatorname{Sym}^{d}(V^{\vee})$ is exactly (the total space of) $\ker(S_{1})$, so $S_{2}|_{\widetilde{X}_{\mathrm{sm}}}$ factors through $\ker(f)=\mathcal{K}_{d}$. We denote the restricted map by

$$
\gamma_{1}:=S_{2}|_{\widetilde{X}_{\mathrm{sm}}}:\quad\widetilde{X}_{\mathrm{sm}}\longrightarrow\mathcal{K}_{d},
$$

a homomorphism of vector bundles over $\mathbb{P}^{2}$. At $\ell\in\mathbb{P}^{2}$, $\gamma_{1}$ sends a polynomial $F$ singular at $\ell$ to its Hessian at $\ell$ (i.e. its “purely second-order” part)

$$
\mathrm{Hess}_{\ell}(F):\ T_{\ell}\mathbb{P}^{2}\times T_{\ell}\mathbb{P}^{2}\to\mathcal{O}(d)|_{\ell}
$$

It is not hard to see that $\gamma_{1}$ is again surjective, so it gives $\widetilde{X}_{\mathrm{sm}}$ the structure of a vector bundle over $\mathsf{Tot}(\mathcal{K}_{d})$.

By [[ACG11](#ref-1), Chapter X, Lemma 2.3], $\widetilde{X}_{\mathrm{node}}=\gamma_{1}^{-1}(\mathbb{V})\subseteq\widetilde{X}_{\mathrm{sm}}$. In other words, $\ell\in V(F)\subseteq\mathbb{P}^{2}$ is a singularity worse than nodal if and only if $\mathrm{Hess}_{\ell}(F)$ is degenerate. We denote the further restriction (of $\gamma_{1}$ on the degenerate locus) by

$$
\gamma_{2}:=\gamma_{1}|_{\widetilde{X}_{\mathrm{node}}}=S_{2}|_{\widetilde{X}_{\mathrm{node}}}:\quad\widetilde{X}_{\mathrm{node}}\longrightarrow\mathbb{V}.
$$

For a clearer picture of these maps defined above, see Diagram (11).

The following proposition provides a nice geometric description of $\widetilde{X}_{\mathrm{node}}$ as is promised in Introduction, through the key diagram of this paper.

###### Proposition 9.

*The diagram below of $\mathrm{GL}_{3}$-equivariant maps commutes, where:*

*[Inline SVG figure not rendered]* (9)

- (i) $\gamma_{2}$ *as defined above gives* $\widetilde{X}_{\mathrm{node}}$ *the structure of a vector bundle over* $\mathbb{V}$*.*
- (ii) $b$ *is surjective and an isomorphism outside of the zero zection* $0:\mathbb{P}^{2}\to\mathbb{V}\subseteq\mathsf{Tot}(\mathcal{K}_{d})$*. It is defined given by*

  $$
  \ b(\ell,[B_{\ell}];\lambda B_{\ell})=(\ell;\lambda B_{\ell})
  $$

  *for* $(\ell,[B_{\ell}],\lambda B_{\ell})\in\mathsf{Tot}(\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)_{|\overline{\mathbb{V}}})$*, where* $\ell\in\mathbb{P}^{2}$*,* $B_{\ell}\in\mathsf{Tot}(\mathcal{K}_{d})$ *a degenerate bilinear form on* $T_{\ell}\mathbb{P}^{2}$*, and* $\lambda\in\mathbb{C}$*.*
- (iii) $\widetilde{q}_{2}$*,* $i$*, and* $\pi$ *are as defined earlier, and* $\rho$ *and* $\psi$ *are the obvious projections to the base space. In particular,* $p_{2}$ *and* $q_{2}$ *(see the beginning of this section) arise in the diagram as* $p_{2}=\psi\circ\gamma_{2}$ *and* $q_{2}=i\circ\widetilde{q}_{2}$*.*

###### Proof.

$\gamma_{2}$ is exactly the pull-back of the bundle $\gamma_{1}:\widetilde{X}_{\mathrm{sm}}\rightarrow\mathsf{Tot}(\mathcal{K}_{d})$ along the inclusion $\mathbb{V}\hookrightarrow\mathsf{Tot}(\mathcal{K}_{d})$, and thus gives $\widetilde{X}_{\mathrm{node}}$ the structure of a vector bundle over $\mathbb{V}$. The remaining statements are clear by construction. ∎

### 5.2 Computation of $\mathrm{CH}^{*}(\mathsf{PNC}_{d})$

Recall that in order to compute $\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d})$, it suffices to understand the image of

$$
i_{*}:\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{\Delta}_{\mathrm{node}})\to\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})).
$$

According to Proposition 9, $\rho$ and $\gamma_{2}$ are both projection to the base space of vector bundles, and $b$ and $\widetilde{q}_{2}$ are both proper surjective. Therefore, the composition $(\widetilde{q}_{2})_{*}\circ(\gamma_{2})^{*}\circ b_{*}\circ\rho^{*}$ gives a surjection of $\mathrm{GL}_{3}$-equivariant Chow groups, and consequently

$$
r:=i_{*}\circ(\widetilde{q}_{2})_{*}\circ(\gamma_{2})^{*}\circ b_{*}\circ\rho^{*}:\quad\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\overline{\mathbb{V}})\rightarrow\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))
$$

has the same image as $i_{*}$ does.

We first describe the generators of $\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\overline{\mathbb{V}})$. In fact, this can be done under more generality for $G$-projective Brauer-Severi schemes, and we carry out the derivation in §7. The following lemma comes from Proposition 19, by taking $X=\overline{\mathbb{V}}$, $B=\mathbb{P}^{2}$, $G=\mathrm{GL}_{3}$ and $L=\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(1)_{|\overline{\mathbb{V}}}$. $L$ is relatively ample because the inclusion $\overline{\mathbb{V}}\hookrightarrow\mathbb{P}(\mathcal{K}_{d})$ is fiber-wise (i.e. over the base $B=\mathbb{P}^{2}$) a plane conic.

###### Lemma 10.

$\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\overline{\mathbb{V}})$ *is generated by $\beta_{xy}:=\alpha^{x}\cdot\pi^{*}h^{y}\ (x=0,1;y=0,1,2)$ as a module over $\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\mathrm{Spec}(\mathbb{C}))=\mathbb{Q}[c_{1},c_{2},c_{3}]$, where $\alpha=c_{1}^{\mathrm{GL}_{3}}(\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(1)|_{\overline{\mathbb{V}}})$ and $h=c_{1}^{\mathrm{GL}_{3}}(\mathcal{O}_{\mathbb{P}^{2}}(1))$.*

Then we describe the images of the generators $\beta_{xy}\ (x=0,1;y=0,1,2)$ under $r$.

###### Proposition 11.

$$
r=i_{*}\circ(\widetilde{q}_{2})_{*}\circ(\gamma_{2})^{*}\circ b_{*}\circ\rho^{*}:\quad\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\overline{\mathbb{V}})\rightarrow\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee}))
$$

*satisfies*

$$
r(\beta_{10})=r(\beta_{11})=r(\beta_{12})=0.
$$

$$
\begin{align*}
r(\beta_{00})= & -2d(d-1)(d-2)(d-3)\cdot c_{2}+2d(d-1)^{2}(d-2)\cdot c_{1}^{2}. \\
r(\beta_{01})= & -2d(d-3)(d^{2}-3d+3)\cdot c_{3}+2d(d-1)(2d^{2}-8d+7)\cdot c_{1}c_{2} \\
 & -2d(d-1)^{2}(d-2)\cdot c_{1}^{3}. \\
r(\beta_{02})= & \ 2d(2d^{3}-10d^{2}+16d-9)\cdot c_{1}c_{3}+2d(d-1)^{2}(d-2)\cdot c_{1}^{4} \\
 & +2d(d-1)(d-2)(d-3)\cdot c_{2}^{2}-2d(d-1)(3d^{2}-11d+9)\cdot c_{1}^{2}c_{2}.
\end{align*}
$$

###### Proof.

When $x=1$, $r(\beta_{1y})=i_{*}\circ(\widetilde{q}_{2})_{*}\circ(\gamma_{2})^{*}\circ b_{*}\circ\rho^{*}(\alpha\cdot\pi^{*}h^{y})=0$ because

$$
b_{*}\circ\rho^{*}(\alpha)=0 \tag{10}
$$

and thus

$$
b_{*}\circ\rho^{*}(\alpha\cdot\pi^{*}h^{y})=(b_{*}\circ\rho^{*}(\alpha))\cdot\psi^{*}(h^{y})=0
$$

by projection formula. Equation (10) is a consequence of the fact that

$$
\rho^{*}(\alpha)=-c_{1}^{\mathrm{GL}_{3}}(\rho^{*}\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)_{|\overline{\mathbb{V}}})=-[\overline{\mathbb{V}}]\quad\in\mathrm{CH}^{*}_{\mathrm{GL}_{3}}\left(\mathsf{Tot}(\mathcal{O}_{\mathbb{P}(\mathcal{K}_{d})}(-1)|_{\overline{\mathbb{V}}})\right),
$$

where $\overline{\mathbb{V}}\subseteq\mathsf{Tot}(\mathbb{P}(\mathcal{K}_{d})(-1)_{|\overline{\mathbb{V}}})$ (the zero section) is mapped by $b$ to a lower-dimensional space, implying that $b_{*}[\overline{\mathbb{V}}]=0$.

When $x=0$, since $b$ is surjective and birational, we have $b_{*}b^{*}=\operatorname{id}$, and thus

$$
r(\beta_{0y})=i_{*}\circ(\widetilde{q}_{2})_{*}((\gamma_{2})^{*}\circ b_{*}\circ\rho^{*}(\pi^{*}h^{y}))=(q_{2})_{*}((p_{2})^{*}(h^{y}))
$$

by the projection formula, where $p_{2}:\widetilde{X}_{\mathrm{node}}\rightarrow\mathbb{P}^{2}$ and $q_{2}:\widetilde{X}_{\mathrm{node}}\rightarrow\operatorname{Sym}^{d}(V^{\vee})$ are the maps defined at the beginning of this section. For computational purposes, we expand the right half of Diagram (9) into the commutative diagram below, where all morphisms are $\mathrm{GL}_{3}$-equivariant.

*[Inline SVG figure not rendered]* (11)

In this diagram, $i$, $p_{2}$, and $q_{2}$ arise respectively as $i=i_{1}\circ i_{2}$, $p_{2}=P\circ j_{1}\circ j_{2}$, and $q_{2}=i\circ\widetilde{q}_{2}=i_{1}\circ i_{2}\circ\widetilde{q}_{2}=Q\circ j_{1}\circ j_{2}$. Applying further the projection formula, we have

$$
r(\beta_{0y})=Q_{*}\left(P^{*}(h^{y})\cdot(j_{1}\circ j_{2})_{*}[\widetilde{X}_{\mathrm{node}}]\right).
$$

We study $(j_{2})_{*}[\widetilde{X}_{\mathrm{node}}]\in\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{X}_{\mathrm{sm}})$ first. Recall that the vector bundle homomorphism $\gamma_{1}$ is realized by $\gamma_{1}(\ell,F)=(\ell,\mathrm{Hess}_{\ell}(F))$, and $\widetilde{X}_{\mathrm{node}}\subseteq\widetilde{X}_{\mathrm{sm}}$ is exactly where $\mathrm{Hess}_{\ell}(F)$ is degenerate. $\gamma_{1}$ may equivalently be interpreted as a section $\gamma_{1}:\widetilde{X}_{\mathrm{sm}}\rightarrow(P\circ j_{1})^{*}(\mathcal{K}_{d})$ of the vector bundle

$$
(P\circ j_{1})^{*}(\mathcal{K}_{d})=(P\circ j_{1})^{*}(\operatorname{Sym}^{2}(\Omega_{\mathbb{P}^{2}})\otimes\mathcal{O}(d)),
$$

and thus a vector bundle homomorphism

$$
\begin{align*}
\gamma_{1}:\ (P\circ j_{1})^{*}(T_{\mathbb{P}^{2}}) & \longrightarrow\quad(P\circ j_{1})^{*}(\Omega_{\mathbb{P}^{2}}(d)) \\
\left(l,F;v\right)\quad & \longmapsto\ \left(l,F;\mathrm{Hess}_{\ell}(F)(v,-)\right)
\end{align*}
$$

over $\widetilde{X}_{\mathrm{sm}}$. Note that all maps above are $\mathrm{GL}_{3}$-equivariant.

By construction, $\widetilde{X}_{\mathrm{node}}$ is exactly the locus of $(l,F)$ such that $\mathrm{Hess}_{\ell}(F)$ is degenerate. That is to say, $\widetilde{X}_{\mathrm{node}}=V(\wedge^{2}\gamma_{1})$ where $\wedge^{2}\gamma_{1}$ is regarded as a $\mathrm{GL}_{3}$-equivariant section of the line bundle

$$
L=(P\circ j_{1})^{*}\left(\wedge^{2}T_{\mathbb{P}^{2}}^{\vee}\otimes\wedge^{2}(\Omega_{\mathbb{P}^{2}}\otimes\mathcal{O}(d))\right)=(P\circ j_{1})^{*}\left(K_{\mathbb{P}^{2}}^{\otimes 2}(2d)\right).
$$

Here $K_{\mathbb{P}^{2}}=\wedge^{2}\Omega_{\mathbb{P}^{2}}$ is the canonical bundle of $\mathbb{P}^{2}$ endowed with the natural $\mathrm{GL}_{3}$-action. By Proposition 9, $\widetilde{X}_{\mathrm{node}}$ is integral of codimension $1$ in $\widetilde{X}_{\mathrm{sm}}$, so we have

$$
(j_{2})_{*}[\widetilde{X}_{\mathrm{node}}]=c_{1}^{\mathrm{GL}_{3}}(L)=(P\circ j_{1})^{*}((2d-6)\cdot h-2\cdot c_{1})\quad\in\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\widetilde{X}_{\mathrm{sm}}).
$$

Here we used $c_{1}^{\mathrm{GL}_{3}}(K_{\mathbb{P}^{2}})=-3\cdot h-c_{1}$, which follows from the ($\mathrm{GL}_{3}$-equivariant) Euler sequence

$$
0\to\Omega_{\mathbb{P}^{2}}\to\mathcal{O}(-1)\otimes V^{\vee}\to\mathcal{O}\to 0.
$$

Combining the above formula with our computation of $(j_{1})_{*}[\widetilde{X}_{\mathrm{sm}}]$ in Equation (5), and plugging it back into $r(\beta_{0y})$, we obtain

$$
\begin{split}r(\beta_{0y})=&Q_{*}\left(P^{*}(h^{y})\cdot P^{*}((2d-6)\cdot h-2\cdot c_{1})\cdot(j_{1})_{*}[\widetilde{X}_{\mathrm{sm}}]\right)\\
=&Q_{*}P^{*}\bigg((h^{y})\cdot((2d-6)\cdot h-2\cdot c_{1})\cdot((d-1)^{3}\cdot h^{3}-(d-1)^{2}\cdot c_{1}h^{2}\\
&+(d-1)\cdot c_{2}h-c_{3})\bigg).\end{split} \tag{12}
$$

Recall that $Q_{*}P^{*}$ is computed by re-writing the expression as a $\deg\leq 2$ polynomial of $h$ by the relation $h^{3}+c_{1}h^{2}+c_{2}h+c_{3}=0$ and then extracting the coefficient of $h^{2}$. The proposition follows easily from here. ∎

###### Proof of Theorem 1.

Recalling that $\mathrm{CH}^{*}(\mathsf{PNC}_{d})=\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d})$ and that

$$
\mathrm{CH}^{*}(\widetilde{\mathsf{PNC}}_{d})=\mathbb{Q}[c_{1},c_{2},c_{3}]/(r(\beta_{00}),r(\beta_{01}),r(\beta_{02}))
$$

by arguments above, we prove the theorem through direct computation. More precisely, for $d\geq 4$, $r(\beta_{00})=0$ gives rise to

$$
(d-3)\cdot c_{2}=(d-1)\cdot c_{1}^{2}. \tag{13}
$$

Comparing it with $r(\beta_{01})=0$, we obtain

$$
(d-3)^{2}(d^{2}-3d+3)\cdot c_{3}=(d-1)^{2}(d^{2}-3d+1)\cdot c_{1}^{3}. \tag{14}
$$

Eventually, noticing that $r(\beta_{02})=-c_{1}\cdot r(\beta_{01})-c_{2}\cdot r(\beta_{00})+2d^{2}(d-2)^{2}\cdot c_{1}c_{3}$, we obtain

$$
2d^{2}(d-2)^{2}\cdot c_{1}c_{3}=0.
$$

The three formulae above give all the relations, so $\mathrm{CH}^{*}(\mathsf{PNC}_{d})=\mathbb{Q}[c_{1}]/(c_{1}^{4})$.

For $d\leq 3$, some of the coefficients in the formulae of $r(\beta_{00}),r(\beta_{01}),r(\beta_{02})$ vanish so these cases need separate consideration. We omit the details. ∎

## 6 Interpretation of generators as tautological classes

The stack $\mathsf{PNC}_{d}$ parametrizes plane nodal curves of arithmetic genus $g=\frac{(d-1)(d-2)}{2}$. This gives us an induced morphism

$$
\epsilon_{d}:\mathsf{PNC}_{d}\to\mathfrak{M}_{g}.
$$

In this section we will compute the pullback of natural tautological classes on $\mathfrak{M}_{g}$ via $\epsilon_{d}$. A crucial input for these calculations is an explicit construction of the universal curve over $\widetilde{\mathsf{PNC}}_{d}$. Let $\mathcal{C}_{d}\subset\mathbb{P}^{2}\times(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})$ be the zero locus of the following section of $P^{*}(\mathcal{O}_{\mathbb{P}^{2}}(d)))$ (recall $P$ is the projection in §4)

$$
(p,F)\mapsto F(p).
$$

We have the following diagonal $\mathrm{GL}_{3}$-action on $\mathcal{C}_{d}$: For $A\in\mathrm{GL}_{3}$,

$$
A\cdot(p,F):=(Ap,F\circ A^{-1}). \tag{15}
$$

Let $\pi_{1}:\mathcal{C}_{d}\to\mathbb{P}^{2}$ and $\pi_{2}:\mathcal{C}_{d}\to\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}$ be the two projections. Since $\pi_{2}$ is a $\mathrm{GL}_{3}$-equivariant morphism, we have an induced morphism

$$
\pi:\Bigg[\frac{\mathcal{C}_{d}}{\mathrm{GL}_{3}}\Bigg]\to\widetilde{\mathsf{PNC}}_{d}.
$$

The lemma below shows that it gives indeed the universal curve.

###### Lemma 12.

*We have a cartesian diagram of stacks:*

*[Inline SVG figure not rendered]*

*where $\mathcal{C}_{g}$ is the universal curve over $\mathfrak{M}_{g}$.*

###### Proof.

Consider the following commutative diagram:

*[Inline SVG figure not rendered]*

where $Z$ is by definition the cartesian product. Since the outer square is cartesian it follows that the left square is cartesian. It follows that $\beta$ is a $\mathrm{GL}_{3}$-torsor. One can check that the induced $\mathrm{GL}_{3}$ action on $\mathcal{C}_{d}$ coincides with (15). Then it follows just as in proof of Proposition 4 that $Z$ is the quotient stack $\Big[\frac{\mathcal{C}_{d}}{\mathrm{GL}_{3}}\Big]$. ∎

### 6.1 The locus of nodal curves

On $\mathfrak{M}_{g}$, we have the codimension $1$ cycle class $\delta$ given by the locus of nodal curves.

###### Proposition 13.

$$
\epsilon_{d}^{*}(\delta)=-d(d-1)^{2}c_{1}.
$$

###### Proof.

Let $\pi$ be the morphism from Lemma 12 . Let $\gamma$ be the codimension $2$ cycle class corresponding to the degeneracy locus of the following map of vector bundles:

$$
d\pi:T_{[\frac{\mathcal{C}_{d}}{\mathrm{GL}_{3}}]}\to\pi^{*}(T_{\widetilde{\mathsf{PNC}}_{d}}).
$$

By definition of $\delta$, we get $\tilde{\epsilon}_{d}^{*}(\delta)=\pi_{*}(\gamma)$. Recall the identification of Chow groups of quotient stacks with equivariant Chow groups. The class $\gamma$ gets identified with the $\mathrm{GL}_{3}$-equivariant degeneracy cycle of the following map of $\mathrm{GL}_{3}$-equivariant vector bundles:

$$
d\pi_{2}:T_{\mathcal{C}_{d}}\to\pi_{2}^{*}(T_{\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}}).
$$

We now show that the degeneracy scheme of $d\pi_{2}$ is equal to the scheme defined as the zero locus of the $\mathrm{GL}_{3}$-equivariant section $S_{1}$ from the proof of Lemma 6. We check this locally. Let $U_{0}$ be the standard open set of $\mathbb{P}^{2}$, where the first homogeneous coordinate is nonzero. The closed embedding

$$
(U_{0}\times\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\cap\mathcal{C}_{d}\to(U_{0}\times\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})
$$

can be identified with

$$
X:=V\left(f:=\sum_{i,j,k}a_{ijk}y^{j}z^{k}\right)\to\mathbb{A}_{y,z}\times\mathbb{A}_{(a_{ijk})_{i,j,k}}\setminus Z,
$$

where $i,j,k$ are in $\mathbb{Z}^{\geq 0}$ and $i+j+k=d$ and $Z$ is the closed subset corresponding to $\widetilde{\Delta}_{\mathrm{node}}$. The tangent bundle $T_{X}$ of $X$ is the kernel bundle of the following map:

$$
\left(\mathbb{C}^{2}\oplus\mathbb{C}^{{d+2}\choose{2}}\right)\otimes\mathcal{O}\to\mathbb{C}\otimes\mathcal{O},
$$

which sends a vector $(y^{\prime},z^{\prime},(a^{\prime}_{ijk})_{i,j,k})$ in the fibre over $p=(\tilde{y},\tilde{z},(\tilde{a}_{ijk})_{i,j,k})\in X$ to

$$
\frac{\partial f}{\partial y}(p)y^{\prime}+\frac{\partial f}{\partial z}(p)z^{\prime}+\sum_{i,j,k}\frac{\partial f}{\partial a_{ijk}}(p)a^{\prime}_{ijk}.
$$

Note that $\frac{\partial f}{\partial a_{d00}}=1$. Assume the coordinate corresponding to $(i,j,k)=(d,0,0)$ is the last entry in $\mathbb{C}^{{d+2}\choose{2}}$. This means that at $p\in X$ the following vectors are a basis of $T_{X,p}$

$$
(1,0,...,0,-\frac{\partial f}{\partial y}(p)),(0,1,0,...,-\frac{\partial f}{\partial z}(p)),\left((0,0,...,1,...-\frac{\partial f}{\partial a_{ijk}}(p)\right)_{(i,j,k)\neq(d,0,0)}
$$

With respect to this basis, the map $d\pi_{2}$ at $p$ is given by the following ${{d+2}\choose{2}}\times\left({{d+2}\choose{2}}+1\right)$ matrix

*[^dagger]*

[^dagger]: pNiceArray (nicematrix)

The degeneracy scheme of $d\pi_{2}$ is given by the zero locus of all ${{d+2}\choose{2}}$-minors of this matrix. But this is the same as

$$
Z\left(\frac{\partial f}{\partial y},\frac{\partial f}{\partial z}\right),
$$

which coincides with $Z(S_{1})\cap(U_{0}\times\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})$. One can run the same argument on the other open charts of $\mathcal{C}_{d}$. Since the degeneracy scheme is of the expected dimension we get that the $\mathrm{GL}_{3}$-equivariant degeneracy cycle is the $\mathrm{GL}_{3}$-equivariant fundamental class of $Z(S_{1})$. By the calculation in the proof of Lemma 6, it follows that the equivariant pushforward of $Z(S_{1})$ under $\pi_{2}$ is given exactly by the claimed formula. ∎

### 6.2 The lambda classes

The relative dualizing sheaf of the universal curve over $\mathfrak{M}_{g}$ is a line bundle. Its pushforward $\mathbb{E}$ is a rank $g$ vector bundle on $\mathfrak{M}_{g}$. The Chern classes of $\mathbb{E}$ are called the lambda classes. We calculate the pullbacks of $\lambda_{i}=c_{i}(\mathbb{E})$ via $\epsilon_{d}$ for $i=1,2,3$.

###### Lemma 14.

*Let $\omega_{\pi_{2}}$ be the relative dualizing sheaf of $\pi_{2}$. Then*

$$
(\pi_{2})_{*}(\omega_{\pi_{2}})=\operatorname{Sym}^{d-3}(V^{\vee})\otimes\det(V^{\vee})\otimes\mathcal{O},
$$

*as $\mathrm{GL}_{3}$-equivariant vector bundles, where $\mathcal{O}$ stands for the trivial bundle.*

###### Proof.

The morphism $\pi_{2}$ is the composition of the inclusion

$$
i:\mathcal{C}_{d}\to\mathbb{P}^{2}\times(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})
$$

and the projection $Q$ (see §4) to the second factor. By [[Liu06](#ref-16), Definition 4.7 in Section 6.4]

$$
\omega_{\pi_{2}}=\det(\mathcal{N}_{i})\otimes i^{*}(\det(\Omega^{1}_{Q})),
$$

where $\mathcal{N}_{i}=i^{*}P^{*}(\mathcal{O}_{\mathbb{P}^{2}}(d))$ in our situation and the sheaf of relative differentials $\Omega^{1}_{Q}=P^{*}(\Omega^{1}_{\mathbb{P}^{2}})$. As a $\mathrm{GL}_{3}$-equivariant bundle,

$$
\det(\Omega^{1}_{Q})=P^{*}(\mathcal{O}_{\mathbb{P}^{2}}(-3))\otimes\det(V^{\vee}).
$$

Therefore, recalling that $\pi_{2}=Q\circ i$, we have

$$
(\pi_{2})_{*}(\omega_{\pi_{2}})=(Q\circ i)_{*}((P\circ i)^{*}(\mathcal{O}_{\mathbb{P}^{2}}(d-3)))\otimes\det(V^{\vee}),
$$

which by the projection formula is equal to

$$
(\pi_{2})_{*}(\omega_{\pi_{2}})=Q_{*}(P^{*}(\mathcal{O}_{\mathbb{P}^{2}}(d-3))\otimes i_{*}(\mathcal{O}_{\mathcal{C}_{d}}))\otimes\det(V^{\vee}).
$$

Consider the ideal sheaf sequence of $\mathcal{C}_{d}$ over $\mathbb{P}^{2}\times(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})$:

$$
0\to P^{*}\mathcal{O}_{\mathbb{P}^{2}}(-d)\to\mathcal{O}\to i_{*}(\mathcal{O}_{\mathcal{C}_{d}})\to 0.
$$

When we twist with $P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)$ and pushforward via $Q$ we get the exact sequence

$$
0\to Q_{*}P^{*}\mathcal{O}_{\mathbb{P}^{2}}(-3)\to Q_{*}P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)\to Q_{*}(P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)\otimes i_{*}\mathcal{O}_{\mathcal{C}_{d}})
$$

$$
\to(R^{1}Q)_{*}(P^{*}\mathcal{O}_{\mathbb{P}^{2}}(-3)).
$$

For every $F\in\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}$ the long exact sequence associated to the exact sequence of sheaves on $\mathbb{P}^{2}$

$$
0\to\mathcal{O}_{\mathbb{P}^{2}}(-3)\to\mathcal{O}_{\mathbb{P}^{2}}(d-3)\to\mathcal{O}_{\mathbb{P}^{2}}(d-3)\otimes\mathcal{O}_{Q^{-1}(F)}\to 0
$$

yields

$$
H^{i}(Q^{-1}(F),P^{*}(\mathcal{O}_{\mathbb{P}^{2}}(-3))|_{Q^{-1}(F)})=H^{i}(\mathbb{P}^{2},\mathcal{O}_{\mathbb{P}^{2}}(-3))=0
$$

for $i=0,1$. Then by Grauerts theorem, we get that

$$
Q_{*}P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)\to Q_{*}(P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)\otimes i_{*}\mathcal{O}_{\mathcal{C}_{d}})
$$

is an isomorphism. Finally, the following observation implies the lemma:

$$
Q_{*}P^{*}\mathcal{O}_{\mathbb{P}^{2}}(d-3)=H^{0}(\mathbb{P}^{2},\mathcal{O}_{\mathbb{P}^{2}}(d-3))\otimes\mathcal{O}.
$$

∎

###### Proposition 15.

*We have the following equations:*

$$
\begin{align*}
\epsilon_{d}^{*}(\lambda_{1}) & =\begin{cases}-{{d}\choose{3}}c_{1}\quad\quad&d\geq 3,\\
0\quad\quad&d<3.\\
\end{cases} \tag{16} \\
\epsilon_{d}^{*}(\lambda_{2}) & =\begin{cases}\frac{1}{2}{{d}\choose{3}}^{2}c_{1}^{2}\quad\quad&d\geq 4,\\
0\quad\quad&d<4.\end{cases} \tag{17} \\
\epsilon_{d}^{*}(\lambda_{3}) & =\begin{cases}-\frac{d^{2}(d-1)(d-2)(5d^{8}-60d^{7}+305d^{6}-855d^{5}+1430d^{4}-1425d^{3}+816d^{2}-288d+216)}{6480(d-3)(d^{2}-3d+3)}c_{1}^{3}\quad&d\geq 4,\\
0&d<4.\end{cases} \tag{18}
\end{align*}
$$

###### Proof.

By Lemma 12, it follows that

$$
\tilde{\epsilon}_{d}^{*}(\lambda_{i})=c_{i}(\pi_{*}\omega_{\pi})
$$

for $i=1,2,3$. Recall the identification of Chow groups of quotient stacks with equivariant Chow groups. The class $c_{i}(\pi_{*}\omega_{\pi})$ gets identified with $c^{\mathrm{GL}_{3}}_{i}((\pi_{2})_{*}\omega_{\pi_{2}})$ for $i=1,2,3$. Let $t_{1},t_{2},t_{3}$ be the Chern roots of $V$. Then by splitting principle and Lemma 14, we get

$$
c^{\mathrm{GL}_{3}}((\pi_{2})_{*}\omega_{\pi_{2}})=\prod_{\begin{subarray}{c}x,y,z\geq 1\\
x+y+z=d\end{subarray}}(1-xt_{1}-yt_{2}-zt_{3}). \tag{19}
$$

We get equation (16) by extracting the coefficient of $t_{1}+t_{2}+t_{3}$. Moreover, since $\pi_{*}\omega_{\pi}$ is a rank $\frac{(d-1)(d-2)}{2}$ bundle, we have $\tilde{\epsilon}_{d}^{*}(\lambda_{2})$ and $\tilde{\epsilon}_{d}^{*}(\lambda_{3})$ vanishes for $d<4$.

When $d\geq 4$, the morphism $\tilde{\epsilon}_{d}$ factors through $\overline{\mathcal{M}}_{g}$ for $d\geq 4$. Recall Mumford’s relation (Eq. (5.5) in [[Mum83](#ref-19)]) on $\overline{\mathcal{M}}_{g}$):

$$
c(\mathbb{E})c(\mathbb{E}^{\vee})=1.
$$

It implies $\lambda_{1}^{2}=2\lambda_{2}$ and, in turn, equation (17).

Equation (18) is slightly more difficult to obtain. Indeed, $\tilde{\epsilon}_{d}^{*}(\lambda_{3})$ is the degree-$3$ part in (19), and thus takes the form

$$
\begin{align*}
\tilde{\epsilon}_{d}^{*}(\lambda_{3})= & A(d)\cdot(t_{1}^{3}+t_{2}^{3}+t_{3}^{3})+B(d)\cdot t_{1}t_{2}t_{3}\ + \\
 & C(d)\cdot(t_{1}^{2}t_{2}+t_{1}t_{2}^{2}+t_{2}^{2}t_{3}+t_{2}t_{3}^{2}+t_{3}^{2}t_{1}+t_{1}t_{3}^{2}).
\end{align*}
$$

One can prove by direct computation (omitted here since irrelevant to the main topic) that for $d\geq 4$, $A(d),B(d),C(d)$ are all polynomials in $d$ of degree not exceeding $9$. Therefore, in order to solve for coefficients of these polynomials, it suffices to compute their values at $10$ different points. We give special values for all $d\leq 20$ as below, computed by Python (codes available upon request).

| $d$ | $A(d)$ | $B(d)$ | $C(d)$ |
| --- | --- | --- | --- |
| 4 | -2 | -16 | -7 |
| 5 | -82 | -592 | -277 |
| 6 | -882 | -6012 | -2877 |
| 7 | -5432 | -35777 | -17332 |
| 8 | -24052 | -154952 | -75642 |
| 9 | -85204 | -540708 | -265314 |
| 10 | -256564 | -1610784 | -793254 |
| 11 | -682264 | -4249674 | -2098404 |
| 12 | -1644214 | -10180104 | -5036889 |
| 13 | -3657654 | -22540804 | -11170159 |
| 14 | -7613606 | -46746700 | -23194171 |
| 15 | -14983696 | -91724451 | -45556056 |
| 16 | -28105896 | -171634736 | -85313956 |
| 17 | -50573096 | -308212856 | -153305796 |
| 18 | -87750056 | -533881056 | -265703676 |
| 19 | -147448208 | -895809492 | -446042328 |
| 20 | -240791978 | -1461127968 | -727822683 |

Using Wolfram Alpha, we obtain

$$
\begin{align*}
A(d) & =-\frac{(d+1)d(d-1)(d-2)(d-3)(5d^{4}-20d^{3}-5d^{2}+50d-12)}{6480}, \\
B(d) & =-\frac{d(d-1)(d-2)(d-3)(10d^{5}-30d^{4}-5d^{3}-45d^{2}-14d-24)}{2160}, \\
C(d) & =-\frac{(d+1)d(d-1)(d-2)(d-3)(5d^{4}-20d^{3}+10d^{2}-10d+6)}{2160}.
\end{align*}
$$

Equation (18) follows then from substituting

$$
\begin{align*}
t_{1}^{3}+t_{2}^{3}+t_{3}^{3}\ = & \ c_{1}^{3}-3c_{1}c_{2}+3c_{3}, \\
t_{1}t_{2}t_{3}\ = & \ c_{3}, \\
t_{1}^{2}t_{2}+t_{1}t_{2}^{2}+t_{2}^{2}t_{3}+t_{2}t_{3}^{2}+t_{3}^{2}t_{1}+t_{1}t_{3}^{2}\ = & \ c_{1}c_{2}-3c_{3},
\end{align*}
$$

and applying the relations (13) and (14).

∎

## 7 Equivariant Chow groups of Brauer-Severi varieties

We work over the base field $\mathbb{C}$, and by *variety*, we mean an integral and separated $\mathbb{C}$-scheme of finite type.

Let $l\in\mathbb{Z}_{\geq 0}$ be a fixed non-negative integer. Throughout, let $f:X\to B$ denote a flat, projective and surjective morphism from a quasi-projective variety $X$ of dimension $d_{X}$ to a quasi-projective variety $B$ of dimension $d_{B}$, satisfying the condition that for all $0\leq i\leq\min(l,d_{B})$ and $b\in B$, the following holds:

$$
\mathrm{CH}_{l-i}(X_{b})=\mathbb{Q},
$$

where $X_{b}$ denotes the fiber of $f$ over $b$.

In this setting we have the following:

###### Theorem 16.

*[*[Via13](#ref-23)*, Theorem 3.2]*

*Let $l\in\mathbb{Z}_{\geq 0}$ and $f:X\to B$ be as above and let $\alpha$ be an hyperplane class on $X$. Then the map*

$$
\Phi_{l}:=\bigoplus_{i=0}^{d_{X}-d_{B}}\alpha^{n-i}\circ f^{*}:\quad\bigoplus_{i=0}^{d_{B}-d_{X}}\mathrm{CH}_{l-i}(B)\longrightarrow\mathrm{CH}_{l}(X)
$$

*is an isomorphism.*

###### Remark 17.

*In the above, $\alpha$ could also be taken to be a relative hyperplane class.*

The primary example to keep in mind for the purposes of this paper is when $f$ is a Brauer-Severi morphism of relative dimension $n$. Specifically, a Brauer-Severi morphism of relative dimension $n$ is to a finitely presented, proper, and flat morphism of varieties $f:X\to B$, where the geometric fibers of $f$ are isomorphic to $\mathbb{P}^{n}$.

In this section, we will prove a $G$-equivariant version of the previous theorem. Let $G$ be a linear algebraic group of dimension $g$ and assume that $f:X\rightarrow B$ is $G$-equivariant with a $G$-linearized relatively ample line bundle $L$. This means that there exists a $G$-linearized vector bundle $E$ on $B$ such that $f$ factors as

$$
f:X\xhookrightarrow{i}\mathbb{P}_{B}(E)\xrightarrow{\pi}B
$$

where $i$ is a $G$-equivariant closed embedding and $\pi$ is the projective bundle map with $L=i^{*}\mathcal{O}_{\mathbb{P}(E)}(1)$. Assume further that the base $B$ is a quasi-projective variety equipped with a $G$-linearized ample line bundle.

Consider a $G$-representation $V$ with $\dim V=v$ such that there exists an open subset $U\subseteq V$ on which $G$ acts freely and $\operatorname{codim}_{U}V\geq d_{X}-l$. We denote by $X_{G}=X\times U/G$, $B_{G}=B\times U/G$ and $f_{G}:X_{G}\to B_{G}$ the induced map.

###### Lemma 18.

*We may choose $V$ and $U$ such that:*

- (i) $B_{G}$ *is a quasi-projective variety (and it is smooth when* $B$ *is);*
- (ii) $f_{G}$ *satisfies the hypothesis of Theorem* 16*.*

###### Proof.

This is classical. We supply the reader with the references.

First, by [[EG98](#ref-11), proof of Lemma 9], we can assume $[U/G]$ is represented by a quasi-projective variety $U/G$. Moreover, since $U\to U/G$ is flat, surjective and locally of finite presentation and $U$ is smooth, by [[Sta18](#ref-20), Lemma 74.8.4], $U/G$ is also smooth.

Then $B\times U\to U$ admits a $G$-linearized relatively ample line bundle (namely the pullback of the one on $B$) and $U\to U/G$ is a $G$-torsor. Therefore by [[MFK94](#ref-17), Proposition 7.1], $[(B\times U)/G]$ is represented by a quasi-projective variety $B_{G}$. As before, [[Sta18](#ref-20), Lemma 74.8.4] implies that $B_{G}$ is smooth when $B$ is. It is clear that $B_{G}$ is irreducible.

Finally, the map $f_{G}$ is flat after the smooth base change $B\times U\ \to B_{G}$, and thus, by [[Sta18](#ref-20), Lemma 35.23.27], $f_{G}$ is flat. Clearly, all the geometric fibers of $f_{G}$ are isomorphic to those of $f$, so, in order to conclude we only need to prove that $f_{G}$ is projective. First observe that, as above, $[(\mathbb{P}_{B}(E)\times U)/G]$ is represented by a variety $\mathbb{P}_{B}(E)_{G}$ and that $E_{G}=(E\times U)/G$ is a line bundle over $B_{G}$. Moreover, the map

$$
\mathbb{P}_{B}(E)\times U\to\mathbb{P}_{B_{G}}(E_{G})
$$

is a $G$-torsor, being the pullback of $B\times U\to B_{G}$ via $\mathbb{P}_{B_{G}}(E_{G})\to B_{G}$. Thus

$$
\mathbb{P}_{B}(E)_{G}=\mathbb{P}_{B_{G}}(E_{G})
$$

is a projective bundle over $B_{G}$ and we clearly have a factorization

$$
f_{G}:X_{G}\hookrightarrow\mathbb{P}_{B}(E)_{G}\to B_{G}.
$$

This concludes the proof of the lemma. ∎

We may thereby bootstrap Theorem 16 to the $G$-equivariant settings.

###### Proposition 19.

*Let $l\in\mathbb{Z}_{\geq 0}$ and $f:X\rightarrow B$ be as above. Then,*

$$
\bigoplus_{i=0}^{d_{X}-d_{B}}\alpha^{i}\circ f^{*}:\quad\bigoplus_{i=0}^{d_{X}-d_{B}}\mathrm{CH}_{l-i}^{G}(B)\xrightarrow{\sim}\mathrm{CH}_{l}^{G}(X)
$$

*is an isomorphism, where $f^{*}=f_{G}^{*}$ is the equivariant pullback and $\alpha=c_{1}^{G}(L)\in\mathrm{CH}^{1}_{G}(X)$ is the ($G$-equivariant) hyperplane section.*

###### Proof.

By Lemma 18, the morphism $f_{G}:X_{G}\rightarrow B_{G}$ satisfies all requirements of Lemma 16. Now, by definition of equivariant Chow groups,

$$
\mathrm{CH}^{G}_{l}(X)=\mathrm{CH}_{l+v-g}(X_{G})
$$

and

$$
\mathrm{CH}^{G}_{l-i}(B)=\mathrm{CH}_{l-i+v-g}(B_{G}),\quad 0\leq i\leq n.
$$

The proposition then follows from Lemma 16 applied to $f_{G}$. ∎

## Appendix A Appendix by Alexis Aumonier: on the cycle map

Using the notation of Sections 3.2 and 4, the cycle class maps are the natural morphisms of rings

$$
\begin{align*}
\mathrm{CH}^{*}(\mathsf{PNC}_{d})\cong\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}) & \to H^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}), \\
\mathrm{CH}^{*}(\mathsf{PSC}_{d})\cong\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}}) & \to H^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{sm}})
\end{align*}
$$

from equivariant Chow groups to (Borel) equivariant cohomology. In this appendix, we explain how to apply the results of [[Aum21](#ref-3)] to compute the cohomology groups appearing in the codomains, though only in a range of degrees growing linearly with $d$, and show that the cycle maps are isomorphisms in that range.

Let us first consider the case of smooth plane curves. In [[Tom14](#ref-21), Corollary 1, p. 431] Tommasi shows that the equivariant cohomology of the moduli of smooth plane curves (in fact, smooth hypersurfaces) vanishes in the range of degrees $0<*<(d+1)/2$ when $d\geq 3$. In particular, the cycle class map is an isomorphism in that range by Theorem 2 for $d\geq 3$. Unfortunately, we do not know what happens in the range $*\geq(d+1)/2$. On the other hand, we will prove a similar result in the case of nodal curves below. Our strategy will be to compare the space of nodal polynomials to an appropriate subspace of the continuous section space of the bundle of principal parts.

Let us write $\mathcal{P}^{2}(\mathcal{O}(d))$ for the total space of the bundle of second order principal parts (we shall never consider the sheaf itself in this appendix, hence no confusion will arise). As smooth (as opposed to algebraic) vector bundles, the exact sequence (8) splits and gives an isomorphism

$$
\mathcal{P}^{2}(\mathcal{O}(d))\cong\mathcal{K}_{d}\oplus\mathcal{P}^{1}(\mathcal{O}(d))
$$

and we define

$$
\mathfrak{T}_{\mathrm{node}}=\mathbb{V}\oplus 0\subset\mathcal{K}_{d}\oplus\mathcal{P}^{1}(\mathcal{O}(d)).
$$

In other words, using the notation of Section 5.1, $\mathfrak{T}_{\mathrm{node}}$ is the subset of the bundle of principal parts $\mathcal{P}^{2}(\mathcal{O}(d))$ consisting of those points $(\ell,B_{\ell},0)$ where $\ell\in\mathbb{P}^{2}$ and $B_{\ell}:T_{\ell}\mathbb{P}^{2}\times T_{\ell}\mathbb{P}^{2}\to\mathcal{O}(d)|_{\ell}$ is a degenerate symmetric bilinear form. From the identification of the global sections

$$
\operatorname{Sym}^{d}(V^{\vee})\cong\Gamma(\mathbb{P}^{2},\mathcal{O}(d))
$$

we see that $\widetilde{\Delta}_{\mathrm{node}}$ consists precisely of those sections whose second order expansion have a value in $\mathfrak{T}_{\mathrm{node}}$. A direct consequence of the main theorem of [[Aum21](#ref-3)] is the following:

###### Theorem 20 ([[Aum21](#ref-3), Theorem 2.13]).

*Let $\Gamma_{\mathcal{C}^{0}}(-)$ denote the topological space (with the compact-open topology) of continuous sections of a bundle. The map*

$$
\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}\to\Gamma_{\mathcal{C}^{0}}(\mathbb{P}^{2},\mathcal{P}^{2}(\mathcal{O}(d))\smallsetminus\mathfrak{T}_{\mathrm{node}}),
$$

*sending a section of $\mathcal{O}(d)$ to its second order expansion, induces an isomorphism in cohomology in the range of degrees $*<d$.*

###### Proof.

It suffices to verify the assumptions of [[Aum21](#ref-3), Theorem 2.13]. The line bundle $\mathcal{O}(1)$ is very ample, so $\mathcal{O}(d)$ is $d$-jet ample (see [[Aum21](#ref-3), Example 2.2]). Furthermore $\mathfrak{T}_{\mathrm{node}}$ is a subvariety of $\mathcal{P}^{2}(\mathcal{O}(d))$ of complex codimension $4$. Indeed, by Remark 7 the variety $\mathbb{V}$ has complex dimension $4$. Noting that the complex vector bundle $\mathcal{P}^{2}(\mathcal{O}(d))$ has rank $6$ over the $2$-dimensional base $\mathbb{P}^{2}$, and using that $\mathfrak{T}_{\mathrm{node}}=\mathbb{V}\oplus 0\cong\mathbb{V}$ has dimension $4$, we get the claimed codimension. In particular, in the notation of [[Aum21](#ref-3), Definition 2.10], the excess is $e(\mathfrak{T}_{\mathrm{node}})=4$. This gives the range of degrees in the theorem. ∎

The main advantage of the continuous section space resides in its amenability to techniques of homotopy theory. In particular, its rational cohomology is easy to compute:

###### Corollary 21.

*There is an isomorphism of graded rings*

$$
H^{*}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}};\mathbb{Q})\cong\Lambda(x_{3},x_{5},x_{7})
$$

*in degrees $*<d$, where the right hand is an exterior algebra on generators in degrees $3,5$ and $7$.*

The proof uses standard manipulations and facts from rational homotopy theory. We have tried to give many references for the unfamiliar reader.

###### Proof.

By Theorem 20 it suffices to compute the rational cohomology of the continuous section space of $\mathcal{P}^{2}(\mathcal{O}(d))\smallsetminus\mathfrak{T}_{\mathrm{node}}$. By construction, this bundle is homotopy equivalent to the fibrewise join

$$
S(\mathcal{P}^{1}(\mathcal{O}(d)))\ \ast_{\mathbb{P}^{2}}\ (\operatorname{Sym}^{2}(\Omega_{\mathbb{P}^{2}})\otimes\mathcal{O}(d)\smallsetminus\mathbb{V}) \tag{20}
$$

where $S(-)$ denotes the sphere bundle. Let $x\in\mathbb{P}^{2}$ be a point, write $D_{x}=(\operatorname{Sym}^{2}(\Omega_{\mathbb{P}^{2}})\otimes\mathcal{O}(d)\smallsetminus\mathbb{V})|_{x}$ for the fibre of the second factor above $x$, and notice that the fibre of the first factor is the $5$-sphere $S^{5}\cong S(\mathbb{C}^{3})\cong S(\mathcal{P}^{1}(\mathcal{O}(d)))|_{x}$. Using that joining with an $n$-sphere amounts up to homotopy to suspending $n+1$ times, we obtain that the fibre of (20) is homotopy equivalent to

$$
S^{5}\ast D_{x}\simeq\Sigma^{6}D_{x}.
$$

By [[FHT01](#ref-13), Proposition 13.9], the suspension $\Sigma^{6}D_{x}$ is rationally equivalent to wedge of Moore spaces. A computation, see eg. [[Dam16](#ref-8), Table 2, page 808], shows that $H^{*}(D_{x};\mathbb{Q})\cong\Lambda(x_{1})$, hence $D_{x}$ is rationally a Moore space, and so is its suspension. We conclude that $\Sigma^{6}D_{x}$ is rationally equivalent to the Moore space $M(\mathbb{Q},7)$, or equivalently the Eilenberg–MacLane space $K(\mathbb{Q},7)$. In fact, using the complex orientation of the complex vector bundle $\mathcal{P}^{2}(\mathcal{O}(d))$, one deduces that the monodromy action is trivial on the rational cohomology of the fibre of $\mathcal{P}^{2}(\mathcal{O}(d))\smallsetminus\mathfrak{T}_{\mathrm{node}}$. Therefore, its fibrewise rationalisation is a principal $K(\mathbb{Q},7)$-bundle over $\mathbb{P}^{2}$. By definition, such a bundle is pulled back from the universal bundle over $K(\mathbb{Q},8)$, hence classified by the represented cohomology class (usually called the Euler class, see [[FHT01](#ref-13), Example 4, page 202]). This cohomology class is in degree $8$, hence must vanish on $\mathbb{P}^{2}$, thus showing that the fibrewise rationalised bundle is trivial.

Now, the rational cohomology of the continuous section space is isomorphic to the cohomology of the section space of the fibrewise rationalised bundle, see eg. [[Mol87](#ref-18), Theorem 5.3]. Using the triviality established above, we obtain rational equivalences:

$$
\Gamma_{\mathcal{C}^{0}}(\mathbb{P}^{2},\mathcal{P}^{2}(\mathcal{O}(d))\smallsetminus\mathfrak{T}_{\mathrm{node}})_{\mathbb{Q}}\simeq\mathrm{Map}(\mathbb{P}^{2},K(\mathbb{Q},7))\simeq K(\mathbb{Q},3)\times K(\mathbb{Q},5)\times K(\mathbb{Q},7).
$$

For the last equivalence, see [[Hae82](#ref-14)] for example. The result then follows from the computation of the cohomology of the right hand side. ∎

We now turn our attention to the $\mathrm{GL}_{3}$-equivariant cohomology and the cycle class map. The following is the main result of this appendix.

###### Theorem 22.

*Let $d\geq 6$. Then the cycle class map*

$$
\mathrm{CH}^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\to H^{*}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})
$$

*is injective. Furthermore, it is an isomorphism in the range of degrees $*<d$.*

###### Remark 23.

*When $d=4$, the cohomology groups of $\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}$ are completely given by [[BGK14](#ref-7), Theorem 2]. The proof below then shows that the cycle class map is an isomorphism in this case.*

###### Remark 24.

*It is very plausible that the result also holds when $d=5$ as the bound of Theorem 20 is perhaps not optimal. In fact, one could wonder if the cycle class map is an isomorphism also for $d\geq 5$. However we do not have any evidence for this stronger claim, nor a reliable strategy to prove or disprove it.*

###### Proof.

In [[Kon22](#ref-15), Theorem 2] Konovalov shows that for $d\geq 4$ there is an isomorphism of rational cohomology rings

$$
H^{*}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\cong H^{*}(\mathrm{SL}_{3}(\mathbb{C}))\otimes H^{*}_{\mathrm{SL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}).
$$

Combined with Corollary 21 and the computation $H^{*}(\mathrm{SL}_{3}(\mathbb{C}))\cong\Lambda(x_{3},x_{5})$ (see eg. [[Dam16](#ref-8), Table 1, page 807]), we obtain an isomorphism of graded rings

$$
H^{*}_{\mathrm{SL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\cong\Lambda(x_{7}) \tag{21}
$$

in degrees $*<d$. In particular the reduced cohomology vanishes in degrees $*\leq 5$ when $d\geq 6$. From the short exact sequence of groups

$$
0\to\mathrm{SL}_{3}(\mathbb{C})\to\mathrm{GL}_{3}(\mathbb{C})\overset{\mathrm{det}}{\to}\mathbb{C}^{\times}\to 0
$$

we obtain a fibration

$$
(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\sslash\mathrm{SL}_{3}(\mathbb{C})\to(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\sslash\mathrm{GL}_{3}(\mathbb{C})\to B\mathbb{C}^{\times},
$$

where $-\sslash-$ denotes the Borel construction. The Serre spectral sequence associated to this fibration has signature

$$
E^{p,q}_{2}=H^{p}(B\mathbb{C}^{\times})\otimes H^{q}_{\mathrm{SL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}})\implies H^{p+q}_{\mathrm{GL}_{3}}(\operatorname{Sym}^{d}(V^{\vee})\smallsetminus\widetilde{\Delta}_{\mathrm{node}}).
$$

By the vanishing result above, there is no room for differentials hitting the $0$th row in degrees $*\leq 6$ in the Serre spectral sequence. The classes there survive and are therefore non-zero in the cohomology of the total space. But these classes are exactly $1,c_{1},c_{1}^{2}$ and $c_{1}^{3}$. The injectivity part of the theorem then follows from Theorem 1 and the fact that the cycle class map is a morphism of $H^{*}(\mathrm{BGL}_{3}(\mathbb{C}))$-algebras. In fact, more is true by this linearity: as $c_{1}^{4}$ vanishes in the Chow ring it has to vanish in cohomology as well. This means that the differential $d_{8}\colon E^{0,7}_{8}\to E^{8,0}_{8}=E^{8,0}_{2}\cong\mathbb{Q}\cdot c_{1}^{4}$ is surjective. Combined with the Leibniz rule, this shows that all the differentials $d_{8}\colon E^{*,7}_{8}\to E^{8+*,0}_{8}$ from the seventh row are surjective. Using the computation (21), one sees that these differentials are isomorphisms when $d>7$ and are the only differentials between groups in total degree $*<d$ as long as $d\geq 6$. This proves the second claim. ∎

## References

- [ACG11] Enrico Arbarello, Maurizio Cornalba, and Phillip A. Griffiths. Geometry of Algebraic Curves Volume II. Springer Berlin, Heidelberg, 2011.
- [AI19] Shamil Asgarli and Giovanni Inchiostro. The picard group of the moduli of smooth complete intersections of two quadrics. Transactions of the American Mathematical Society, 372(5):3319–3346, 2019.
- [Aum21] Alexis Aumonier. An h-principle for complements of discriminants. arXiv preprint arXiv:2112.00326, 2021.
- [Ben12a] Olivier Benoist. Degrés d’homogénéité de l’ensemble des intersections complètes singulières. Annales de l’Institut Fourier, 62(3):1189–1214, 2012.
- [Ben12b] Olivier Benoist. Espaces de modules d’intersections complètes lisses. Ph.D. thesis, 2012.
- [Ben13] Olivier Benoist. Séparation et propriété de Deligne-Mumford des champs de modules d’intersections complètes lisses. J. Lond. Math. Soc. (2), 87(1):138–156, February 2013.
- [BGK14] AS Berdnikov, AG Gorinov, and NS Konovalov. Conical resolutions and cohomology of the moduli spaces of nodal hypersurfaces. arXiv preprint arXiv:1402.5946, 2014.
- [Dam16] James Damon. Topology of exceptional orbit hypersurfaces of prehomogeneous spaces. Journal of Topology, 9(3):797–825, 05 2016.
- [DL23] Andrea Di Lorenzo. Intersection theory on moduli of smooth complete intersections. Math. Z., 304(3), July 2023.
- [EF09] Dan Edidin and Damiano Fulghesu. The integral chow ring of the stack of hyperelliptic curves of even genus. Mathematical Research Letters, 16(1):27–40, 2009.
- [EG98] Dan Edidin and William Graham. Equivariant intersection theory(with an appendix by angelo vistoli: The chow ring of $\mathrm{M}2$). Inventiones mathematicae, 131(3):595–634, 1998.
- [EH16] David Eisenbud and Joe Harris. 3264 and All That: A Second Course in Algebraic Geometry. Cambridge University Press, 2016.
- [FHT01] Yves Félix, Stephen Halperin, and Jean-Claude Thomas. Rational Homotopy Theory. Springer New York, 2001.
- [Hae82] André Haefliger. Rational homotopy of the space of sections of a nilpotent bundle. Transactions of the American Mathematical Society, 273(2):609–620, 1982.
- [Kon22] Nikolay Konovalov. A division theorem for nodal projective hypersurfaces. Mathematische Zeitschrift, 302(3):1585–1592, August 2022.
- [Liu06] Q. Liu. Algebraic Geometry and Arithmetic Curves. Oxford graduate texts in mathematics. Oxford University Press, 2006.
- [MFK94] David Mumford, John Fogarty, and Frances Kirwan. Geometric invariant theory, Third Edition, volume 34 of Ergebnisse der Mathematik und ihrer Grenzgebiete (2). Springer, 1994.
- [Mol87] Jesper Michael Moller. Nilpotent spaces of sections. Transactions of the American Mathematical Society, 303(2):733, October 1987.
- [Mum83] David Mumford. Towards an Enumerative Geometry of the Moduli Space of Curves, pages 271–328. Birkhäuser Boston, Boston, MA, 1983.
- [Sta18] The Stacks Project Authors. Stacks Project. https://stacks.math.columbia.edu, 2018.
- [Tom14] Orsola Tommasi. Stable cohomology of spaces of non-singular hypersurfaces. Advances in Mathematics, 265:428–440, November 2014.
- [Vak22] Ravi Vakil. The rising sea. Notes, 2022.
- [Via13] Charles Vial. Algebraic cycles and fibrations. Documenta Mathematica, 18:1521–1553, 2013.

Department of Mathematics, ETH Zürich, Rämistrasse 101, 8092 Zürich, Switzerland

*e-mail address:* alessio.cela@math.ethz.ch

Department of Pure Mathematics *&* Mathematical Statistics, University of Cambridge, Cambridge, UK

*e-mail address:* au270@cam.ac.uk

Sorbonne Université and Université Paris Cité, CNRS, IMJ-PRG, F-75005 Paris, France

*e-mail address:* xiaohanyan@imj-prg.fr

Department of Pure Mathematics *&* Mathematical Statistics, University of Cambridge, Cambridge, UK

*e-mail address:* aa2099@cam.ac.uk