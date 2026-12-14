# Casimirs of the Virasoro Algebra

Jean-François Fortin

Email:

jean-francois.fortin@phy.ulaval.ca

Affiliation:

⋆

†

Département de Physique, de Génie Physique et d’Optique, Université Laval, Québec, QC G1V 0A6, Canada,

‡

Department of Physics, Yale University, New Haven, CT 06520, USA

Lorenzo Quintavalle

Email:

lorenzo.quintavalle.1@ulaval.ca

Affiliation:

⋆

†

Département de Physique, de Génie Physique et d’Optique, Université Laval, Québec, QC G1V 0A6, Canada,

‡

Department of Physics, Yale University, New Haven, CT 06520, USA

Witold Skiba

Email:

witold.skiba@yale.edu

Affiliation:

⋆

†

Département de Physique, de Génie Physique et d’Optique, Université Laval, Québec, QC G1V 0A6, Canada,

‡

Department of Physics, Yale University, New Haven, CT 06520, USA

## Abstract

We explicitly solve a recurrence relation due to Feigin and Fuchs to obtain the Casimirs of the Virasoro algebra in terms of the inverse of the Shapovalov form. Combined with our recent result for the inverse Shapovalov form, this allows us to write the Casimir operators as linear combinations of products of singular vectors.

## I Introduction

Casimir operators of an algebra $\mathfrak{g}$ are elements of the center of the corresponding universal enveloping algebra $U(\mathfrak{g})$. As such, they commute with all elements of $\mathfrak{g}$. This fundamental property makes Casimirs powerful tools in the theory of representations. For example, since the number of independent Casimirs is equal to the rank of $\mathfrak{g}$ when it is semisimple, there exist proper sets of independent Casimirs that are in one-to-one correspondence with the set of numbers labeling irreducible representations. In other words, for any state in an irreducible representation, acting with a proper set of Casimirs determines to which (unitary) irreducible representation that state belongs.

For some algebras, the number of Casimirs in the universal enveloping algebra is not sufficient to completely label irreducible representations. In these cases, one can introduce generalized Casimirs, which are elements of the center of a natural extension of the universal enveloping algebra including infinite sums of products of generators. In the context of this paper, we will not distinguish between generalized Casimirs and Casimirs, using the latter term for both.

Amongst many others throughout physics, Casimirs have several applications in conformal field theory (CFT). For example, for finite-dimensional conformal algebras, there exist commuting differential operators associated to Casimirs [1, 2] whose eigenfunctions are conformal blocks—the building blocks of correlation functions decomposed through the operator product expansion. In two-dimensional CFTs [3], the global conformal algebra, which is isomorphic to $\mathfrak{sl}(2,\mathbb{R})\oplus\mathfrak{sl}(2,\mathbb{R})$, gets promoted to two copies of the celebrated infinite-dimensional Virasoro algebra. Many aspects of the Virasoro representation theory have been studied extensively [4]. For instance, the presence of the singular vectors [5, 6, 7] has had important consequences, as they led to exact solutions of the so-called minimal models [8]. It might thus be surprising that one of the two independent (generalized) Casimirs of the Virasoro algebra, which is of rank two, is yet to be fully determined.

Virasoro Casimirs were first studied in [9] from their action on modules over the Virasoro algebra. The systematic method presented there leads to a recurrence relation that translates into level expansions for the Virasoro Casimirs. In their present form, the results of [9] are however not suited to find all-level solutions. Virasoro Casimirs also appeared in string field theory [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20], where a particular choice of Casimirs is related to the string gauge-covariant action. In all cases, the Virasoro Casimir associated with the string gauge-covariant action was ultimately expanded to some low orders as in [9].

The goal of this paper is to find a complete solution for generic Virasoro Casimirs, which we will obtain with the help of a refinement of the recurrence relation due to Feigin and Fuchs [9]. Our results are general and expressible in terms of the inverse of the Shapovalov form [21, 22], which we recently determined in terms of the singular vectors and their conformal dimensions [23]. We thus provide new expressions for Virasoro Casimirs as functions of the singular vector data, although general formulae for singular vectors are only known in some simple cases [24, 25].

This paper is organized as follows. In Section II we present a lightning review of the Virasoro algebra to establish our notation. Section III focuses on Killing forms and shows that this approach is not suited for Casimirs of the Virasoro algebra. In Section IV we use the defining property of Casimirs to obtain the recurrence relation of Feigin and Fuchs [9]. Our approach refines their recurrence relation and allows us to solve it in all generality in terms of the inverse Shapovalov form, and ultimately singular vectors. Section V investigates relations between the generic Casimirs computed in the previous section, while we conclude with an outlook on the implications of our results in Section VI. Finally, Appendix A shows that our results extend to arbitrary algebras.

## II Virasoro Algebra

The infinite-dimensional Virasoro algebra is spanned by $\{L_{n}\,|\,n\in\mathbb{Z}\}$ together with a central element $\hat{c}$. The commutation relations are

$$
\begin{gathered}=(n-m)L_{n+m}+\frac{\hat{c}}{12}n(n^{2}-1)\delta_{n+m,0},\\
[\hat{c},L_{n}]=0,\end{gathered}
$$

(1)

and the global conformal algebra is the subalgebra of (1) spanned by $\{L_{\pm 1},L_{0}\}$.

Irreducible representations of the Virasoro algebra are constructed from Verma modules. A Verma module $V(h,c)$, indexed by the central charge $c$ and the conformal dimension $h$, is built from a lowest-weight state $\ket{h,c}$ and its descendants

$$
L_{-\mathrm{i}\mkern 1.0mu}\ket{h,c}\equiv L_{-i_{l_{\mathrm{i}}\mkern 1.0mu}}\cdots L_{-i_{1}}\ket{h,c}.
$$

(2)

Here the lowest-weight state satisfies

$$
\displaystyle L_{0}\ket{h,c} \displaystyle=h\ket{h,c},
$$

(3)

$$
\displaystyle\hat{c}\ket{h,c} \displaystyle=c\ket{h,c},
$$

$$
\displaystyle L_{n>0}\ket{h,c} \displaystyle=0,
$$

and descendants are characterized by $\mathrm{i}\mkern 1.0mu=(i_{1},\cdots,i_{l_{\mathrm{i}}\mkern 1.0mu})$ which is an ordered partition of level $|\mathrm{i}\mkern 1.0mu|=\sum_{j=1}^{l_{\mathrm{i}}\mkern 1.0mu}i_{j}$ and length (or number of parts) $l_{\mathrm{i}}\mkern 1.0mu$. Ordered partitions of level $\ell$ are thus elements of

$$
\mathbb{O}_{\ell}=\left\{\mathrm{i}\mkern 1.0mu=(i_{1},\cdots,i_{l_{\mathrm{i}}\mkern 1.0mu})\in\mathbb{Z}_{+}^{l_{\mathrm{i}}\mkern 1.0mu}\,\bigg|\,|\mathrm{i}\mkern 1.0mu|=\ell\right\}.
$$

(4)

Arbitrary states can be expressed as linear combinations of (2), but the commutation relations (1) imply that they are not linearly independent. A basis is furnished through standard partitions, as in

$$
L_{-\mu}\ket{h,c}\equiv L_{-\mu_{l_{\mu}}}\cdots L_{-\mu_{1}}\ket{h,c},
$$

(5)

where $\mu=(\mu_{1},\cdots,\mu_{l_{\mu}})$ is an element of

$$
\displaystyle\mathbb{P}_{\ell} \displaystyle=\biggl\{\mu=(\mu_{1},\cdots,\mu_{l_{\mu}})\in\mathbb{Z}_{+}^{l_{\mu}}\,\bigg|\,|\mu|=\ell
$$

(6)

$$
\displaystyle\And 1\leq\mu_{1}\leq\cdots\leq\mu_{l_{\mu}}\biggr\}.
$$

Hence, in the following we use Latin letters $\mathrm{i}\mkern 1.0mu,\ldots$, typeset in roman, for ordered partitions and Greek letters $\mu,\ldots$ for standard partitions. Moreover, the central charge $c$ will be parametrized by the more useful quantity $t$ through

$$
c=13-6t-\frac{6}{t},
$$

(7)

and, to simplify notation, it will be dropped from the lowest-weight states, $\ket{h}\equiv\ket{h,c}$.

### II.1 Singular Vectors

Verma modules are irreducible representations of the Virasoro algebra when they do not contain singular (a.k.a. null) vectors. Singular vectors occur for specific lowest-weight conformal dimensions dictated by

$$
h_{\expectationvalue{r,s}}=\frac{t(r+1)-(s+1)}{2}\frac{(r-1)-t^{-1}(s-1)}{2},
$$

(8)

where $(r,s)$ is any pair of positive integers. The associated singular vectors at level $\ell=rs$,

$$
L_{\expectationvalue{r,s}}\ket{h_{\expval{r,s}}}\equiv v_{\expectationvalue{r,s}}^{\mu}L_{-\mu}\ket{h_{\expval{r,s}}},
$$

(9)

behave as lowest-weight states in the sense that they are annihilated by the action of $L_{n>0}$. The coefficients $v_{\expectationvalue{r,s}}^{\mu}$ in (9) are functions of $r$, $s$ and $t$ and they are conventionally normalized such that $v_{\expectationvalue{r,s}}^{(1,\cdots,1)}=1$.

Singular vectors can be understood by means of the Shapovalov form [21, 22], the symmetric bilinear form

$$
[S_{\ell}(h,c)]_{\mu\nu}=\bra{h}L_{\mu}L_{-\nu}\ket{h}.
$$

(10)

Here the dual state $\bra{h}$ of the dual Verma module $\tilde{V}(h,c)$ is obtained from Hermitian conjugation, $\bra{h}\equiv(\ket{h})^{\dagger}$ with scalar product $\innerproduct{h}{h}=1$. Since Hermitian conjugation naturally maps positive (negative) generators to negative (positive) generators as $(L_{n})^{\dagger}\equiv L_{-n}$, a basis for the dual Verma module is thus spanned by

$$
\bra{h}L_{\mu}\equiv\bra{h}L_{\mu_{1}}\cdots L_{\mu_{l_{\mu}}},
$$

(11)

with $\mu\in\mathbb{P}$. The Shapovalov form is therefore constructed from the scalar product $\innerproduct{\cdot}{\cdot}$. Evidently, from (3) one has $\innerproduct{v}{w}=0$ when the levels of $\ket{v}$ and $\ket{w}$ are different, thus the Shapovalov form (10) is zero if $|\mu|\neq|\nu|$. Moreover, for fixed identical levels $\absolutevalue{\mu}=\absolutevalue{\nu}\equiv\ell$, the Shapovalov form can be represented by a square matrix of dimension $p(\ell)=\dim\mathbb{P}_{\ell}$, which is the number of standard partitions of $\ell$.

Singular vectors at level $\ell$ occur when the rank of the matrix associated to the Shapovalov form (10) is smaller than $p(\ell)$. They can be studied quite simply from the determinant of the Shapovalov form, which at level $\ell$ is given by the Kac determinant formula

$$
\det S_{\ell}(h,c)\propto\prod_{\begin{subarray}{c}r,s\geq 1\\
rs\leq\ell\end{subarray}}(h-h_{\expectationvalue{r,s}})^{p(\ell-rs)},
$$

(12)

where the constant of proportionality, which does not depend on $h$, is unimportant to the current discussion. Singular vectors correspond thus to eigenvectors of the Shapovalov form with vanishing eigenvalues, $[S_{rs}(h_{\expectationvalue{r,s}},c)]_{\mu\nu}v_{\expectationvalue{r,s}}^{\nu}=0$. The latter identity implies in fact the presence of a singular vector in the Verma module $V(h_{\expectationvalue{r,s}},c)$ at level $rs$ given by (9). As such, singular vectors are orthogonal to all the other states and must be removed from modules to generate irreducible representations. As a final remark on singular vectors, we note that concrete expressions exist for $r$ or $s$ equal to one or two [24, 25] while for arbitrary $r$ and $s$ only some properties [7] and computational methods [26, 27] are known.

### II.2 Casimirs

To achieve our goal of determining the Virasoro Casimirs, which we will do in terms of the inverse of the Shapovalov form (10), we need to introduce two important quantities, ${S}_{\mu\nu}^{\phantom{\mu\nu}\alpha\beta}(L_{0},\hat{c})$ and ${R}_{\mu\nu}^{\phantom{\mu\nu}\lambda}$, defined by

$$
\begin{gathered}L_{\mu}L_{-\nu}=L_{-\alpha}{S}_{\mu\nu}^{\phantom{\mu\nu}\alpha\beta}(L_{0},\hat{c})L_{\beta}\,,\\
L_{-\mu}L_{-\nu}={R}_{\mu\nu}^{\phantom{\mu\nu}\lambda}L_{-\lambda}\,,\qquad L_{\mu}L_{\nu}={R}_{\nu\mu}^{\phantom{\nu\mu}\lambda}L_{\lambda}\,.\end{gathered}
$$

(13)

In the first definition the sums are understood to be bounded by $|\alpha|\leq|\nu|$ and $|\beta|\leq|\mu|$ with $|\alpha|-|\beta|=|\nu|-|\mu|$ due to the Virasoro algebra, while in the second and third definitions the sums are constrained by $|\lambda|=|\mu|+|\nu|$. It is interesting to point out that ${S}_{\mu\nu}^{\phantom{\mu\nu}\alpha\beta}(L_{0},\hat{c})$ in (13) can be seen as a generalization of the Shapovalov form (10) since ${S}_{\mu\nu}^{\phantom{\mu\nu}()()}(L_{0},\hat{c})=[S_{\ell}(L_{0},\hat{c})]_{\mu\nu}$ where $|\mu|=|\nu|=\ell$.

These quantities are very useful when expressing the normal ordering of Virasoro generators, and will be used repeatedly throughout our derivation of arbitrary Casimirs, which we will denote as

$$
\mathcal{C}(M_{0})=\sum_{\ell\geq 0}L_{-\mu}[M_{\ell}(L_{0},\hat{c})]^{\mu\nu}L_{\nu}.
$$

(14)

The overall form of (14) is dictated by commutativity, with $|\mu|=|\nu|=\ell$ originating from commutation with $L_{0}$ and $M_{\ell>0}(L_{0},\hat{c})$ functions of $M_{0}(L_{0},\hat{c})$ arising from commutation with $L_{n\neq 0}$. As stressed in the introduction, strictly speaking, (14) are standard Casimirs in the universal enveloping algebra only when the sum truncates, while they live in a natural extension of the universal enveloping algebra when it does not. The latter will be the relevant case for the Virasoro algebra. Finally, in the following we will abuse notation and sometimes designate $L_{\expectationvalue{r,s}}$ singular vectors, even though the state is missing.

## III Casimirs from the Killing Form

Casimir operators are often determined starting from Killing forms, in other words from the structure constants ${f}_{ij}^{\phantom{ij}k}$ of the algebra $[X_{i},X_{j}]={f}_{ij}^{\phantom{ij}k}X_{k}$ with elements $\{X_{i}\}$. In this section we will follow this path for the Virasoro algebra, with its non-trivial structure constants ${f}_{nm}^{\phantom{nm}p}=(n-m)\delta_{n+m,p}$ and ${f}_{nm}^{\phantom{nm}\hat{c}}=\frac{1}{12}n(n^{2}-1)\delta_{n+m,0}$.

We will argue that this procedure succeeds for the global subalgebra but fails for the whole Virasoro algebra. This failure is due to Cartan’s criterion that states that the quadratic Killing form is non-degenerate if and only if the algebra is semisimple, which is not the case for Virasoro.

### III.1 Global

The quadratic Casimir $\mathcal{Q}$ of the global algebra can be simply computed from the quadratic Killing form

$$
g_{nm}={f}_{ni}^{\phantom{ni}j}{f}_{mj}^{\phantom{mj}i}=-2(3n^{2}-1)\delta_{n+m,0},
$$

(15)

where the sums have support for $\{\pm 1,0\}$, leading to

$$
\displaystyle\mathcal{Q} \displaystyle=2g^{nm}L_{n}L_{m}=L_{0}^{2}-\frac{1}{2}L_{-1}L_{1}-\frac{1}{2}L_{1}L_{-1}
$$

(16)

$$
\displaystyle=\mathcal{C}(L_{0}(L_{0}-1)),
$$

in the notation of (14). Hence $M_{0}(L_{0})=L_{0}(L_{0}-1)$, $M_{1}(L_{0})=-1$ and the series truncates. Having only one independent Casimir, all other Casimirs constructed from generalized Killing forms are dependent on $\mathcal{Q}$.

### III.2 Local

Perhaps surprisingly, the quadratic Killing form for the Virasoro algebra vanishes. Indeed, using $\zeta$-function regularization it is given by

$$
\displaystyle g_{nm} \displaystyle={f}_{ni}^{\phantom{ni}j}{f}_{mj}^{\phantom{mj}i}=-\sum_{j\in\mathbb{Z}}(2n-j)(n+j)\delta_{n+m,0}
$$

(17)

$$
\displaystyle=[2\zeta(-2)-2n^{2}(1+2\zeta(0))]\delta_{n+m,0},
$$

which is zero after evaluating the $\zeta$-functions. This degeneracy translates to all Killing forms, hence it is impossible to construct Casimirs for the Virasoro algebra from the Killing procedure. This fact is in agreement with Cartan’s criterion, as stated above.

## IV Casimirs from Commutativity

Nevertheless, it is possible to study generic Casimirs $\mathcal{C}(M_{0})$ as represented in (14) through their commutation properties. Indeed, for any partition $\lambda$, commutativity leads to

$$
\displaystyle 0 \displaystyle=[\mathcal{C}(M_{0}),L_{-\lambda}]
$$

(18)

$$
\displaystyle=\sum_{\ell\geq 0}L_{-\alpha}\left\{{R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{\ell}(L_{0}+|\rho|,\hat{c})]^{\mu\nu}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho\beta}(L_{0},\hat{c})\right.
$$

$$
\displaystyle\left.-{R}_{\lambda\mu}^{\phantom{\lambda\mu}\alpha}[M_{\ell}(L_{0},\hat{c})]^{\mu\beta}\right\}L_{\beta},
$$

where we performed a normal ordering in the two terms of the commutator through the use of (13). This implies

$$
\displaystyle{\displaystyle R}_{\lambda\mu}^{\phantom{\lambda\mu}\alpha}[M_{\ell}(L_{0},\hat{c})]^{\mu\beta}
$$

(19)

$$
\displaystyle={R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{\ell}(L_{0}+|\rho|,\hat{c})]^{\mu\nu}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho\beta}(L_{0},\hat{c}),
$$

for all partitions $\alpha$, $\beta$ and $\lambda$. Since ${R}_{\lambda()}^{\phantom{\lambda()}\alpha}=\delta_{\lambda}^{\alpha}$, setting $\beta$ as the empty partition in (19) leads to

$$
M_{0}(L_{0},\hat{c})\delta_{\lambda}^{\alpha}={R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{|\mu|}(L_{0}+|\rho|,\hat{c})]^{\mu\nu}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho()}(L_{0},\hat{c}),
$$

(20)

where now $|\alpha|=|\lambda|=\ell$, which can be recast as a recurrence relation that determines $M_{\ell>0}(L_{0},\hat{c})$ as functions of $M_{0}(L_{0},\hat{c})$.

To proceed, it is convenient to reintroduce explicit sums in (20) to extract the empty partition from the sum over $\rho$ with $|\rho|=\ell-|\nu|$,

$$
\displaystyle M_{0}(L_{0},\hat{c})\delta_{\lambda}^{\alpha}=\sum_{\nu}[M_{\ell}(L_{0},\hat{c})]^{\alpha\nu}[S_{\ell}(L_{0},\hat{c})]_{\nu\lambda}
$$

(21)

$$
\displaystyle+\sum_{\begin{subarray}{c}\mu,\nu,\rho\\
0\leq|\mu|=|\nu|<\ell\end{subarray}}{R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{|\mu|}(L_{0}+|\rho|,\hat{c})]^{\mu\nu}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho()}(L_{0},\hat{c}),
$$

and re-express (21) in matrix notation as

$$
M_{\ell}(L_{0},\hat{c})=[M_{0}(L_{0},\hat{c})\mathds{1}_{\ell}-A_{\ell}(L_{0},\hat{c})]S_{\ell}^{-1}(L_{0},\hat{c}),
$$

(22)

with the explicit definition of the $A$-matrix being

$$
\displaystyle{\displaystyle[A_{\ell}(L_{0},\hat{c})]}^{\alpha}_{\phantom{\alpha}\lambda}
$$

(23)

$$
\displaystyle=\sum_{\begin{subarray}{c}\mu,\nu,\rho\\
0\leq|\mu|=|\nu|<\ell\end{subarray}}{R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{|\mu|}(L_{0}+|\rho|,\hat{c})]^{\mu\nu}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho()}(L_{0},\hat{c}).
$$

Equation (22) is the recurrence relation we were looking for, determining $M_{\ell}(L_{0},\hat{c})$ in terms of $M_{i<\ell}(L_{0},\hat{c})$ through $A_{\ell}(L_{0},\hat{c})$, although (23) is not in its most convenient form yet.

It is desirable to express (23) solely in terms of the Shapovalov form and its inverse by computing the following quantity in two different ways:

$$
\displaystyle\bra{h}L_{\mu}L_{\nu}L_{-\lambda}\ket{h} \displaystyle=[S_{|\mu|}(h,c)]_{\mu\rho}{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho()}(h,c),
$$

(24)

$$
\displaystyle\bra{h}L_{\mu}L_{\nu}L_{-\lambda}\ket{h} \displaystyle={R}_{\nu\mu}^{\phantom{\nu\mu}\beta}[S_{|\mu|+|\nu|}(h,c)]_{\beta\lambda},
$$

where both identities originate from (13) used in different orders. As a consequence,

$$
{S}_{\nu\lambda}^{\phantom{\nu\lambda}\rho()}(L_{0},\hat{c})=[S_{|\mu|}^{-1}(L_{0},\hat{c})]^{\rho\mu}{R}_{\nu\mu}^{\phantom{\nu\mu}\beta}[S_{|\mu|+|\nu|}(L_{0},\hat{c})]_{\beta\lambda},
$$

(25)

and (23) becomes

$$
\displaystyle{\displaystyle[A_{\ell}(L_{0},\hat{c})]}^{\alpha}_{\phantom{\alpha}\lambda}=\sum_{\begin{subarray}{c}\mu,\nu,\rho,\beta,\gamma\\
0\leq|\mu|=|\nu|=i<\ell\end{subarray}}\!\!\!{R}_{\mu\rho}^{\phantom{\mu\rho}\alpha}[M_{i}(L_{0}+\ell-i,\hat{c})]^{\mu\nu}
$$

(26)

$$
\displaystyle\times[S_{\ell-i}^{-1}(L_{0},\hat{c})]^{\rho\gamma}{R}_{\nu\gamma}^{\phantom{\nu\gamma}\beta}[S_{\ell}(L_{0},\hat{c})]_{\beta\lambda}.
$$

Going back to the recurrence relation (22) with the $A$-matrix expressed in terms of the inverse Shapovalov form, contributions to generic Casimirs at level $\ell$ must satisfy

$$
\displaystyle L_{-\mu}[M_{\ell}(L_{0},\hat{c})]^{\mu\nu}L_{\nu}
$$

(27)

$$
\displaystyle=L_{-\mu}M_{0}(L_{0},\hat{c})[S_{\ell}^{-1}(L_{0},\hat{c})]^{\mu\nu}L_{\nu}
$$

$$
\displaystyle-\sum_{i<\ell}L_{-\alpha}L_{-\mu}[M_{i}(L_{0}+\ell-i,\hat{c})]^{\alpha\beta}
$$

$$
\displaystyle\times[S_{\ell-i}^{-1}(L_{0},\hat{c})]^{\mu\nu}L_{\nu}L_{\beta}.
$$

At this point, the recursive use of the improved recurrence relation (27) results in the generic Casimirs

$$
\displaystyle\mathcal{C}(M_{0})=M_{0}(L_{0},\hat{c})+\sum_{\ell\geq 1}\sum_{\mathrm{i}}\mkern 1.0mu(-1)^{l_{\mathrm{i}}\mkern 1.0mu-1}L_{-\mu_{l_{\mathrm{i}}\mkern 1.0mu}}\cdots L_{-\mu_{1}}
$$

(28)

$$
\displaystyle\times\{M_{0}(L_{0}+\xi_{l_{\mathrm{i}}\mkern 1.0mu},\hat{c})-M_{0}(L_{0}+\ell,\hat{c})\}
$$

$$
\displaystyle\times[S_{i_{l_{\mathrm{i}}\mkern 1.0mu}}^{-1}(L_{0}+\xi_{l_{\mathrm{i}}\mkern 1.0mu},\hat{c})]^{\mu_{l_{\mathrm{i}}\mkern 1.0mu}\nu_{l_{\mathrm{i}}\mkern 1.0mu}}\cdots[S_{i_{1}}^{-1}(L_{0}+\xi_{1},\hat{c})]^{\mu_{1}\nu_{1}}
$$

$$
\displaystyle\times L_{\nu_{1}}\cdots L_{\nu_{l_{\mathrm{i}}\mkern 1.0mu}},
$$

where $\mathrm{i}\mkern 1.0mu=(i_{1},\cdots,i_{l_{i}})\in\mathbb{O}_{\ell}$ are ordered partitions of length $l_{\mathrm{i}}\mkern 1.0mu$ such that $|\mathrm{i}\mkern 1.0mu|=\ell$. Here the $\mu$’s and $\nu$’s are standard partitions (not parts thereof) such that $|\mu_{k}|=|\nu_{k}|=i_{k}$, thus $\mu_{k}=(\mu_{k1},\cdots,\mu_{kl_{\mu_{k}}})\in\mathbb{P}_{i_{k}}$ and similarly for $\nu$’s. The remaining quantity appearing in (28) is defined for an ordered partition $\mathrm{i}\mkern 1.0mu$ as

$$
\xi_{j}=\sum_{1\leq k<j}i_{k},\qquad\xi_{1}\equiv 0.
$$

(29)

Equations (28) and (29) are our first main results. We note that since $M_{0}(L_{0},\hat{c})$ depends on both $L_{0}$ and $\hat{c}$, setting $M_{0}(L_{0},\hat{c})=M_{0}(L_{0})$ and $M_{0}(L_{0},\hat{c})=M_{0}(\hat{c})$ provides two (families of) independent Casimirs, as expected. The central charge Casimirs are however trivial, in the sense that $\mathcal{C}(M_{0}(\hat{c}))=M_{0}(\hat{c})$, hence for what follows they will be omitted from the discussion. Furthermore, our results generalize directly to more complicated algebras, as discussed in Appendix A.

It is now straightforward to apply (28) and (29) to both the global subalgebra and the Virasoro algebra.

### IV.1 Global

Generic global Casimirs simplify greatly since there is only one partition per level, given by $\mu=(1,\cdots,1)$, and the inverse Shapovalov form is $S_{\ell}^{-1}(L_{0})=\frac{1}{\ell!(2L_{0})_{\ell}}$. Using (28) and (29), they are thus

$$
\mathcal{C}^{g}(M_{0})=\sum_{\ell\geq 0}L_{-1}^{\ell}M_{\ell}(L_{0})L_{1}^{\ell},
$$

(30)

with

$$
\displaystyle M_{\ell}(L_{0}) \displaystyle=\sum_{\begin{subarray}{c}\mathrm{i}\mkern 1.0mu\\
|\mathrm{i}\mkern 1.0mu|=\ell\end{subarray}}\frac{(-1)^{l_{\mathrm{i}}\mkern 1.0mu-1}\{M_{0}(L_{0}+\xi_{l_{\mathrm{i}}\mkern 1.0mu})-M_{0}(L_{0}+\ell)\}}{i_{l_{\mathrm{i}}\mkern 1.0mu}!(2L_{0}+2\xi_{l_{\mathrm{i}}\mkern 1.0mu})_{i_{l_{\mathrm{i}}\mkern 1.0mu}}\cdots i_{1}!(2L_{0}+2\xi_{1})_{i_{1}}}
$$

(31)

$$
\displaystyle=\sum_{k\geq 0}\frac{(-\ell)_{k}(2L_{0}+2k-1)}{(2L_{0}+k-1)_{\ell+1}\ell!k!}M_{0}(L_{0}+k),
$$

for any function $M_{0}(L_{0})$.

As a check of our formula, setting $M_{0}(L_{0})=L_{0}(L_{0}-1)$ in (31) leads to

$$
\displaystyle M_{\ell}(L_{0}) \displaystyle=-\frac{2(-\ell+2)_{\ell}(L_{0}+\ell)}{(2L_{0}+\ell)_{\ell+1}(\ell!)^{2}}
$$

(32)

$$
\displaystyle\times[(\ell-1)L_{0}(L_{0}-1)+\ell^{2}(2L_{0}+\ell)],
$$

which reproduces the quadratic Casimir $\mathcal{Q}$ (16).

### IV.2 Local

It was shown in [23] that the inverse Shapovalov form for the Virasoro algebra can be expressed in terms of products of singular vectors as

$$
\displaystyle L_{-\mu}[S_{\ell}^{-1}(L_{0},\hat{c})]^{\mu\nu}L_{\nu}=\sum_{\boldsymbol{r}\cdot\boldsymbol{s}=\ell}L_{\expectationvalue{r_m,s_m}}\cdots L_{\expectationvalue{r_1,s_1}}
$$

(33)

$$
\displaystyle\times\frac{q_{\expectationvalue{r_1,s_1},\cdots,\expectationvalue{r_m,s_m}}}{L_{0}-h_{\expectationvalue{r_1,s_1}}}L_{\expectationvalue{r_1,s_1}}^{\dagger}\cdots L_{\expectationvalue{r_m,s_m}}^{\dagger},
$$

where the coefficients are given by

$$
\displaystyle q_{\expectationvalue{r_1,s_1},\cdots,\expectationvalue{r_m,s_m}}
$$

(34)

$$
\displaystyle=\frac{\prod_{i=1}^{m}q_{\expectationvalue{r_i,s_i}}}{\prod_{j=2}^{m}\left(h_{\expectationvalue{r_{j-1},s_{j-1}}}+r_{j-1}s_{j-1}-h_{\expectationvalue{r_j,s_j}}\right)},
$$

and

$$
\frac{1}{q_{\expectationvalue{r,s}}}\!=\!\frac{2(-1)^{rs+1}}{rs}\!\prod_{j=1}^{r}(jt)_{s}(-jt)_{s}\!\prod_{k=1}^{s}(k/t)_{r}(-k/t)_{r}.
$$

(35)

Plugging (33) into (28) we obtain an explicit form for generic Virasoro Casimirs in terms of the singular vectors and their conformal dimensions. Indeed,

$$
\displaystyle\mathcal{C}(M_{0}) \displaystyle=M_{0}(L_{0},\hat{c})+\sum_{\ell\geq 1}\sum_{\mathrm{i}}\mkern 1.0mu(-1)^{l_{\mathrm{i}}\mkern 1.0mu-1}\sum_{\boldsymbol{r}^{j}\cdot\boldsymbol{s}^{j}=i_{j}}\left[\prod_{j=l_{\mathrm{i}}\mkern 1.0mu}^{1}L_{\expectationvalue{r_{m_j}^j,s_{m_j}^j}}\cdots L_{\expectationvalue{r_1^j,s_1^j}}\right]
$$

(36)

$$
\displaystyle\times\{M_{0}(L_{0}+\xi_{l_{\mathrm{i}}\mkern 1.0mu},\hat{c})-M_{0}(L_{0}+\ell,\hat{c})\}\left[\prod_{j=l_{\mathrm{i}}\mkern 1.0mu}^{1}\frac{q_{\expectationvalue{r_1^j,s_1^j},\cdots,\expectationvalue{r_{m_j}^j,s_{m_j}^j}}}{L_{0}+\xi_{j}-h_{\expectationvalue{r_1^j,s_1^j}}}\right]\left[\prod_{j=1}^{l_{\mathrm{i}}\mkern 1.0mu}L_{\expectationvalue{r_1^j,s_1^j}}^{\dagger}\cdots L_{\expectationvalue{r_{m_j}^j,s_{m_j}^j}}^{\dagger}\right],
$$

which is our last main result. Here it is understood that $\prod_{j=l_{\mathrm{i}}\mkern 1.0mu}^{1}a_{j}\equiv a_{l_{\mathrm{i}}\mkern 1.0mu}\cdots a_{1}$, contrary to $\prod_{j=1}^{l_{\mathrm{i}}\mkern 1.0mu}a_{j}\equiv a_{1}\cdots a_{l_{\mathrm{i}}\mkern 1.0mu}$.

We note in passing that (22) is the recurrence relation presented in [9], although in [9] the $A$-matrix was left unspecified and, as a direct consequence, the recurrence relation could not be solved.

## V (In)Dependence

Ignoring the trivial case of the central charge, there exists a single non-trivial independent Casimir for either the Virasoro algebra or its global subalgebra. Therefore, generic Casimirs obtained in (28), which depend on the arbitrary function $M_{0}(L_{0},\hat{c})$, must be related.

### V.1 Global

The simplicity of the quadratic global Casimir $\mathcal{Q}$, obtained through the Killing form in (16), renders it a natural candidate from which all possible global Casimirs should be expressible. It is actually straightforward to argue that generic global Casimirs can be written as

$$
\mathcal{C}^{g}(M_{0})=M_{0}\left(\frac{1}{2}\left(1-\sqrt{1+4\mathcal{Q}}\right)\right).
$$

(37)

Indeed, (37) can be easily understood by formally expanding the square root in terms of powers of the quadratic global Casimir according to

$$
\displaystyle\frac{1}{2}\left(1-\sqrt{1+4\mathcal{Q}}\right) \displaystyle=-\sum_{k\geq 1}2^{2k-1}\genfrac{(}{)}{0.0pt}{}{1/2}{k}\mathcal{Q}^{k}
$$

(38)

$$
\displaystyle=L_{0}+\text{terms with $L_{n\neq 0}$},
$$

which generates $L_{0}$, followed by a second formal expansion of $M_{0}$ around $L_{0}$ resulting in $\mathcal{C}^{g}(M_{0})=M_{0}(L_{0})+\cdots$, in agreement with (14).

### V.2 Local

Since the Killing procedure failed, there is a priori no obvious natural choice for the independent Casimir for the Virasoro algebra. To make progress, it is enlightening to first introduce the Fock space representation of the local algebra (1). It is constructed from the infinite Heisenberg algebra $\{a_{n}|n\in\mathbb{Z}\}$ with commutation relations

$$
[a_{n},a_{m}]=n\delta_{n+m,0},
$$

(39)

which allow representing the Virasoro generators as

$$
L_{n}=\frac{1}{2}\sum_{m\in\mathbb{Z}}:a_{n-m}a_{m}:-\frac{1}{\sqrt{2}}\left(\sqrt{t}-\frac{1}{\sqrt{t}}\right)(n+1)a_{n}.
$$

(40)

The normal ordering in (40), defined as

$$
:a_{n}a_{m}:\,=\begin{cases}a_{n}a_{m}&m\geq n\\
a_{m}a_{n}&m<n\end{cases},
$$

(41)

leads to

$$
[L_{n},a_{m}]=-ma_{n+m}-\frac{1}{\sqrt{2}}\left(\sqrt{t}-\frac{1}{\sqrt{t}}\right)n(n+1)\delta_{n+m,0},
$$

(42)

and ultimately implies the Virasoro algebra (1) with central charge corresponding to (7).

By direct translation of (14), local Casimirs in Fock space take the form $\mathcal{C}^{F}(m_{0})=\sum_{\ell\geq 0}a_{-\mu}[m_{\ell}(a_{0},\hat{c})]^{\mu\nu}a_{\nu}$ with the commutativity conditions $[\mathcal{C}^{F}(m_{0}),a_{n}]=0$ for all $n\in\mathbb{Z}$. However, the Heisenberg algebra (39) implies that local Casimirs are functions of $a_{0}$ only. Hence, following the global case, local Casimirs (14) are given by

$$
\displaystyle\mathcal{C}(M_{0}) \displaystyle=M_{0}\left(\frac{1}{2}a_{0}^{2}-\frac{1}{\sqrt{2}}\left(\sqrt{t}-\frac{1}{\sqrt{t}}\right)a_{0},\hat{c}\right)
$$

(43)

$$
\displaystyle=m_{0}(a_{0},\hat{c})=\mathcal{C}^{F}(m_{0}),
$$

since formally expanding $a_{0}$ in the Virasoro generators gives

$$
\frac{1}{2}a_{0}^{2}-\frac{1}{\sqrt{2}}\left(\sqrt{t}-\frac{1}{\sqrt{t}}\right)a_{0}=L_{0}+\text{terms with $L_{n\neq 0}$},
$$

(44)

according to (40), and a second formal expansion of $M_{0}$ around $L_{0}$ generates $\mathcal{C}(M_{0})=M_{0}(L_{0},\hat{c})+\cdots$.

Therefore, the local equivalent of functions of $\frac{1}{2}\left(1-\sqrt{1+4\mathcal{Q}}\right)$ in (37) corresponds now to functions of $\frac{1}{2}a_{0}^{2}-\frac{1}{\sqrt{2}}\left(\sqrt{t}-\frac{1}{\sqrt{t}}\right)a_{0}$ in (43).

From this discussion, we can identify a few possible natural choices for which Casimir to consider:

- • the natural Casimir operator of the Heisenberg algebra given by $$ \hskip 10.0pta_{0}=\mathcal{C}\!\left(\!\frac{1}{\sqrt{2}}\!\left(\!\sqrt{t}-\!\frac{1}{\sqrt{t}}\right)\pm\sqrt{2L_{0}+\frac{1}{2}\!\left(t-2+\frac{1}{t}\right)}\right)\!,\! $$ (45) as dictated by (40), with the plus (minus) sign corresponding to $t\in[0,1]$ ($t\notin[0,1]$);
- • $M_{0}(L_{0},\hat{c})=L_{0}$, which provides the simplest expression for all coefficients;
- • $M_{0}(L_{0},\hat{c})=L_{0}(L_{0}-1)$, which asymptotes to the quadratic global Casimir in the $c\to\infty$ limit.

## VI Conclusions

In this work, we derived an improved version of a recurrence relation for Virasoro Casimirs due to Feigin and Fuchs [9] and solved it in terms of the inverse of the Shapovalov form. Our result, displayed in (28), yields an all-level solution for generic Virasoro Casimirs in terms of an arbitrary function of the Virasoro generator $L_{0}$. In our previous work [23], we determined the inverse Shapovalov form in terms of the singular vector data. Combining this with our result (28), we have thus succeeded in expressing generic Virasoro Casimirs as functions of the singular vectors and their conformal dimensions (36).

Several interesting consequences arise as byproducts of our work. First, our result delineates the pole structure of generic Virasoro Casimirs, which are located at the singular vector conformal dimensions and integral shifts thereof. Moreover, any combination of generators $L_{n\neq 0}$ appearing in generic Virasoro Casimirs can be grouped into products of singular vectors $L_{\expectationvalue{r,s}}$.

A second interesting consequence is an expression for the element $a_{0}$ of the infinite Heisenberg algebra in terms of Virasoro generators. Indeed, since $a_{0}$ is a Virasoro Casimir, it has an expansion of the type $a_{0}=\mathcal{C}(M_{0})$ for some appropriate choice of $M_{0}(L_{0},\hat{c})$ given in (45). In other words, our result leads to an equation effectively inverting the relation (40) for $a_{0}$. An intriguing future avenue of research would be to invert (40) for all $a_{n}$, that is expressing all elements of the infinite Heisenberg algebra in terms of the elements of the Virasoro algebra.

As mentioned in the introduction, the gauge-covariant action of strings is related to a particular Virasoro Casimir, thus our formulation in terms of singular vectors might have potential applications in that context.

Yet another interesting outcome of our work is an expression for generic Casimirs of arbitrary algebras, as discussed in Appendix A. This result can potentially be leveraged in the context of other infinite-dimensional algebras, like the Kac-Moody algebras.

Finally, our all-level expression of the generic Virasoro Casimirs might be of interest in the study of Virasoro conformal blocks. For example, for four-point correlation functions, expressing the Virasoro generators in our Casimirs in terms of differential operators acting on two points, it is possible to transform our Casimirs into differential operators of the cross-ratio. These Casimir differential operators would have as eigenfunctions conformal blocks for exchanged states $\ket{h,c}$ with eigenvalues $M_{0}(h,c)$. Obviously, progress in this direction requires knowing the explicit form of the singular vectors. Moreover, the resulting Casimir differential operators would be of infinite order. Nevertheless, such objects might shed some light on the structure of Virasoro conformal blocks, which are notoriously complicated. We aim to address these questions in the future.

###### Acknowledgements.

We thank Micheal Lau, Christopher Raymond, David Ridout, and especially Pierre Mathieu for illuminating discussions. JFF is grateful to the CERN theory group for its hospitality. This work was supported by NSERC (JFF and LQ) and the US Department of Energy under grant DE-SC00-17660 (WS).

## Appendix A Casimirs for Arbitrary Algebras

Equation (28) is general in that it translates easily to arbitrary algebras of rank $r$ with a Cartan-Weyl basis $\{H^{i},E^{\alpha},E^{-\alpha}\}$ such that $i\in\{1,\cdots,r\}$ and $\alpha=(\alpha^{1},\cdots,\alpha^{r})\in\{\alpha_{1},\alpha_{2},\cdots\}$ are the positive roots.

With $\alpha$, $\alpha_{1}$ and $\alpha_{2}$ positive roots and $|\alpha|^{2}=\sum_{1\leq i\leq r}\alpha^{i}\alpha^{i}$, the relevant part of the algebra is given by

$$
\begin{gathered}=0,\\
[H^{i},E^{\alpha}]=\alpha^{i}E^{\alpha},\\
[H^{i},E^{-\alpha}]=-\alpha^{i}E^{-\alpha},\\
[E^{\alpha},E^{-\alpha}]=\frac{2}{|\alpha|^{2}}\sum_{1\leq i\leq r}\alpha^{i}H^{i},\\
[E^{\alpha_{1}},E^{\alpha_{2}}]=\begin{cases}N_{\alpha_{1},\alpha_{2}}E^{\alpha_{1}+\alpha_{2}}&\text{$\alpha_{1}+\alpha_{2}$ a positive root}\\
0&\text{otherwise}\end{cases},\end{gathered}
$$

(46)

where $N_{\alpha_{1},\alpha_{2}}$ are constants. Hence, for a highest-weight state $\ket{\lambda}$ with weight $\lambda=(\lambda^{1},\cdots,\lambda^{r})$ such that

$$
H^{i}\ket{\lambda}=\lambda^{i}\ket{\lambda},\qquad E^{\alpha}\ket{\lambda}=0,
$$

(47)

where $\alpha$ is a positive root, an associated basis for the descendants can be constructed with some ordering of the positive roots such as $A=(\alpha_{1},\cdots,\alpha_{1},\alpha_{2},\cdots,\alpha_{2},\cdots)$ where $\alpha_{i}$ appears $p_{i}$ times,

$$
E^{-A}\ket{\lambda}\equiv\cdots(E^{-\alpha_{2}})^{p_{2}}(E^{-\alpha_{1}})^{p_{1}}\ket{\lambda}.
$$

(48)

Proceeding naturally with the dual space,

$$
\bra{\lambda}E^{A}\equiv\bra{\lambda}(E^{\alpha_{1}})^{p_{1}}(E^{\alpha_{2}})^{p_{2}}\cdots,
$$

(49)

the associated Shapovalov form is thus simply

$$
\begin{gathered}{}^{AB}=\bra{\lambda}E^{A}E^{-B}\ket{\lambda},\\
|A|=\sum_{j}p_{j}\alpha_{j},\end{gathered}
$$

(50)

where we stress that $|A|$ is a vector. As a consequence, (28) becomes

$$
\displaystyle\mathcal{C}(M_{0}) \displaystyle=M_{0}(H)+\sum_{i\geq 1}\sum_{\{A,B\}}(-1)^{i-1}E^{-A_{i}}\cdots E^{-A_{1}}
$$

(51)

$$
\displaystyle\times\{M_{0}(H-\xi_{i})-M_{0}(H-\xi_{i+1})\}
$$

$$
\displaystyle\times[S_{|A_{i}|}^{-1}(H-\xi_{i})]_{A_{i}B_{i}}\cdots[S_{|A_{1}|}^{-1}(H-\xi_{1})]_{A_{1}B_{1}}
$$

$$
\displaystyle\times E^{B_{1}}\cdots E^{B_{i}},
$$

with

$$
\xi_{j}=\sum_{1\leq k<j}|A_{k}|.
$$

(52)

We note that the sum over $i$ in (51) counts the number of copies of the inverse Shapovalov form. At this point, one can indeed verify that (51) for $\mathfrak{su}(3)$ generates the standard quadratic and cubic $\mathfrak{su}(3)$ Casimirs by taking appropriate choices for $M_{0}$.

As a final remark, being general, (51) might be of interest in the study of other algebras where the Killing form approach fails, for instance the infinite-dimensional Kac-Moody algebras.

## References

- [1] F. A. Dolan and H. Osborn, “Conformal Partial Waves: Further Mathematical Results”, arxiv:1108.6194.
- [2] I. Buric, S. Lacroix, J. A. Mann, L. Quintavalle and V. Schomerus, “Gaudin models and multipoint conformal blocks: general theory”, JHEP 2110, 139 (2021), arxiv:2105.00021.
- [3] P. Di Francesco, P. Mathieu and D. Senechal, “Conformal Field Theory”, Graduate Texts in Contemporary Physics, Springer-Verlag (1997), New York.
- [4] K. Iohara and Y. Koga, “Representation Theory of the Virasoro Algebra”, Springer Monographs in Mathematics, Springer London (2011).
- [5] V. G. Kac, “Contravariant form for infinite-dimensional Lie algebras and superalgebras”, in: “Group Theoretical Methods in Physics”, pp. 441–445, ed.: W. Beiglböck, A. Böhm and E. Takasugi, Springer Berlin Heidelberg (1979), Berlin, Heidelberg.
- [6] B. L. Feigin and D. B. Fuks, “Invariant skew symmetric differential operators on the line and verma modules over the Virasoro algebra”, Funct. Anal. Appl. 16, 114 (1982).
- [7] B. L. ”Feigin and D. B. Fuchs, “Representations of the Virasoro algebra”, in: “Representation of Lie groups and related topics”, pp. 465–-554, ed.: A. M. Vershik and D. P. Zhelobenko, Gordon & Breach, https://api.semanticscholar.org/CorpusID:116941378.
- [8] A. A. Belavin, A. M. Polyakov and A. B. Zamolodchikov, “Infinite Conformal Symmetry in Two-Dimensional Quantum Field Theory”, Nucl. Phys. B 241, 333 (1984).
- [9] B. Feigin and D. Fuks, “Operatory Kazimira v modulyakh nad algebroi Virasoro”, Dokl. Akad. Nauk SSSR 269, 1057 (1983).
- [10] C. B. Thorn, “Comments on Covariant Formulations of String Theories”, Phys. Lett. B 159, 107 (1985), [Addendum: Phys.Lett.B 160, 430 (1985)].
- [11] M. Kaku, “Locality in the Gauge Covariant Field Theory of Strings”, Phys. Lett. B 162, 97 (1985).
- [12] A. Neveu, J. H. Schwarz and P. C. West, “Gauge Symmetries of the Free Bosonic String Field Theory”, Phys. Lett. B 164, 51 (1985).
- [13] A. Neveu and P. C. West, “Gauge Symmetries of the Free Supersymmetric String Field Theories”, Phys. Lett. B 165, 63 (1985).
- [14] D. Friedan, “String field theory”, Nucl. Phys. B 271, 540 (1986).
- [15] W. Siegel and B. Zwiebach, “Gauge String Fields”, Nucl. Phys. B 263, 105 (1986).
- [16] T. Banks and M. E. Peskin, “Gauge Invariance of String Fields”, Nucl. Phys. B 264, 513 (1986).
- [17] M. Kaku, “Gauge Field Theory of Covariant Strings”, Nucl. Phys. B 267, 125 (1986).
- [18] M. A. Awada, “The Gauge Covariant Formulation of Interacting Strings and Superstrings”, Phys. Lett. B 172, 32 (1986).
- [19] H. Neuberger, “BRS Cohomology and Casimir Operators”, Phys. Lett. B 188, 214 (1987).
- [20] M. Kaku, “String Field Theory”, Int. J. Mod. Phys. A 2, 1 (1987).
- [21] R. C. Brower and C. B. Thorn, “Eliminating spurious states from the dual resonance model”, Nucl. Phys. B 31, 163 (1971).
- [22] N. N. Shapovalov, “On a bilinear form on the universal enveloping algebra of a complex semisimple Lie algebra”, Func. Anal. Appl. 6, 307 (1972).
- [23] J.-F. Fortin, L. Quintavalle and W. Skiba, “Virasoro completeness relation and the inverse Shapovalov form”, Phys. Rev. D 111, 085010 (2025), arxiv:2409.12224.
- [24] L. Benoit and Y. Saint-Aubin, “Degenerate Conformal Field Theories and Explicit Expression for Some Null Vectors”, Phys. Lett. B 215, 517 (1988).
- [25] D. V. Millionshchikov, “Virasoro singular vectors”, Functional Analysis and Its Applications 50, 219 (2016).
- [26] M. Bauer, P. Di Francesco, C. Itzykson and J. B. Zuber, “Covariant differential equations and singular vectors in Virasoro representations”, Nucl. Phys. B 362, 515 (1991).
- [27] A. Kent, “Singular vectors of the Virasoro algebra”, Phys. Lett. B 273, 56 (1991), hep-th/9204097.