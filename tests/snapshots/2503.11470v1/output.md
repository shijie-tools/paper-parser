# Topological Dictionary LearningThanks: Grimaldi is with the Department of Computer, Control and Management Engineering, Sapienza University of Rome, Via Ariosto, 25, 00185 Rome, Italy. Claudio Battiloro is a Postdoctoral Fellow at the Biostatistics Department of Harvard University, 655 Huntington Ave, Boston, MA 02115, USA. Di Lorenzo is with the Department of Information Engineering, Electronics, and Telecommunications, Sapienza University of Rome, Via Eudossiana 18, 00184 Rome, Italy. E-mail: enrico.grimaldi@uniroma1.it, cbattiloro@hsph.harvard.edu, paolo.dilorenzo@uniroma1.it. This work has been supported by the SNS JU project 6G-GOALS under the EU’s Horizon program Grant Agreement No 101139232 [1], and by European Union under the Italian National Recovery and Resilience Plan of NextGenerationEU, partnership on Telecommunications of the Future (PE00000001- program RESTART). A preliminary version of this work was presented in [2].

Enrico Grimaldi

Claudio Battiloro

Affiliation:

and Paolo Di Lorenzo,

## Abstract

The aim of this paper is to introduce a novel dictionary learning algorithm for sparse representation of signals defined over combinatorial topological spaces, specifically, regular cell complexes. Leveraging Hodge theory, we embed topology into the dictionary structure via concatenated sub-dictionaries, each as a polynomial of Hodge Laplacians, yielding localized spectral topological filter frames. The learning problem is cast to jointly infer the underlying cell complex and optimize the dictionary coefficients and the sparse signal representation. We efficiently solve the problem via iterative alternating algorithms. Numerical results on both synthetic and real data show the effectiveness of the proposed procedure in jointly learning the sparse representations and the underlying relational structure of topological signals.

###### Index Terms:

Topological signal processing, dictionary learning, Hodge theory, sparse coding.

## I Introduction

In recent years, Graph Signal Processing (GSP) has garnered significant research attention as it extends traditional signal processing to irregular domains, where signals are defined over the vertices of a graph rather than within Euclidean spaces [3]. This framework broadens signal processing to encompass non-metric spaces, utilizing proximity relationships to represent and analyze complex data structures. Advances in GSP have led to the development of numerous methods for effectively analyzing and processing such signals [4]. The main feature of these processing tools is that they intrinsically depend on the graph’s connectivity, which is encoded into the structure of the adopted shift operator, such as the adjacency and Laplacian matrices. From the definition of graph (shift) operator, is possible to derive graph filters and graph Fourier transforms [5], offering a robust framework for tasks such as spectral analysis, clustering [6], and sampling [7] within this non-metric setting. However, despite their popularity and widespread use, graph-based representations are inherently limited in that they can only capture pairwise relationships [8, 9]. In complex interconnected systems, interactions often cannot be reduced to simple pairwise relationships, making graph representations incomplete and potentially inefficient. For instance, in biological networks, interactions among genes, proteins, or metabolites often involve multi-way relationships, which cannot be fully captured using graphs [10]. Similarly, in neuroscience, groups of neurons may activate simultaneously, reflecting higher-order relationships [11]. These limitations have catalyzed a renewed interest in extending GSP to account for multi-way relationships, giving rise to the emergent field of Topological Signal Processing (TSP) [12, 13].

TSP extends signal processing to domains defined over combinatorial topological spaces, such as simplicial complexes and cell complexes. Both these domains are combinatorial topological spaces able to encode multi-way and hierarchical relationships, enabling sophisticated adjacency schemes among cells (nodes or groups of nodes) beyond standard graph adjacency. Informally, a cell complex can be seen as an augmented graph in which nodes, edges, and induced cycles are cells. While nodes are adjacent if connected by an edge, edges can be lower neighbors if sharing a node or upper neighbors if part of the same induced cycle. Cell complexes also come with a rich algebraic description, but there is large space for exploration to different combinatorial topological spaces, based on the specific computational and modeling needs [14]. This transition to topological domains, building upon the advancements in GSP, has already made substantial contributions [15], spanning from the introduction of FIR filters for simplicial and cell complex signals [16, 17], to the definition of a generalized Laplacian for embedding simplicial complexes into traditional graphs [18], as well as the introduction of models like the self-driven graph Volterra model [19], capable of capturing higher-order interactions in network data. Moreover, TSP has also influenced the world of machine learning and data science: many researchers introduced Topological Data Analysis techniques for extracting features to be fed to classical Machine Learning [20] or Deep Learning models [21]. The rising field of Topological Deep Learning couples TSP techniques with neural models, through the extension of the message-passing framework of Graph Neural Networks [22] to higher-order topological domains [23], or through latent topology inference [24]. Motivation and Related Works. Many real-world signals are compressible, meaning that they admit some sparse representation over a certain basis. Consequently, a fundamental problem in signal processing is sparse representation [25], whose aim is designing overcomplete dictionaries of atoms (i.e. frames) that can represent signals as linear combinations of only a few atoms in the dictionary [26]. This approach often implies the definition of analytical dictionaries, i.e., structured atoms based on mathematical modeling that can be designed starting from the given domain and assuming a certain signal class. For instance, in the Euclidean domain, several techniques such as the JPEG for image signals [27], and the MPEG and MP3 for video/audio signals [28], rely on dictionaries based on Fourier transform, wavelets, or curvelets for compression. Another possibility is to infer the dictionary structure from available training signals, a procedure known as dictionary learning (DL) [29], [30]. Renowned DL approaches generally fall into three main categories [29]: i) probabilistic estimation methods [31], ii) clustering or vector quantization [32, 33], iii) domain-informed parametric dictionaries [34, 35]. Generally, analytic dictionaries are faster to implement but vulnerable to model mismatching; whereas, learnable dictionaries are often robust to different signal classes, but have larger complexity due to the required training phase.

Localized dictionaries for sparsely representing graph-based data have been extensively studied, see, e.g., [36, 37, 38, 39]. The seminal work in [36] introduced a computationally efficient method for constructing invertible spectral graph wavelet transforms using the graph Laplacian, enabling localized analysis across diverse problem domains. In [37], the authors proposed graph Slepians—a class of graph signals maximally concentrated on a specific vertex set while perfectly localized within a spectral band. The study in [38] developed a tight frame design for graph signals, adapting Meyer-type kernels to align with the energy distribution of specific signal classes, seamlessly integrating graph topology with signal features. Lastly, [39] provides an excellent overview of localized spectral graph filter frames, constructed by localizing patterns (i.e., spectral filters) to various regions of the graph. In this context, several approaches to graph-based dictionary learning have been proposed as well [40, 41, 42, 43]. In [40], a parametric dictionary learning algorithm was introduced for sparse graph signal representation, integrating data adaptation, graph localization, and computational efficiency. The work in [41] proposed a dictionary learning method that jointly exploits graph topology and data manifold structure, ensuring smoothness in dictionary atoms and sparse representations while learning an adaptive graph Laplacian. In [42], an online Graph Dictionary Learning approach was presented, utilizing Gromov-Wasserstein divergence to model graphs as convex combinations of dictionary atoms, facilitating efficient representation, embedding, and subspace tracking. Lastly, [43] introduced a Laplacian-Regularized Dictionary Learning framework, combining dictionary and graph structure learning through Proximal Alternating Linearized Minimization, offering both batch and online optimization variants.

Considering more general topological domains going beyond graphs, the literature related to sparse signal representation is much more scarce. Some works have proposed analytical dictionaries for topological signals [12, 44, 45]. In fact, generalizing what has been done for graph signals, a natural basis for signal representation is given by the topological Fourier modes, i.e., the eigenvectors of Hodge Laplacians [46, 12]. However, since Fourier modes are generally non-sparse and thus inefficient for representing localized signals, the work in [44] proposed a family of wavelets for simplicial signals, respecting the Hodge decomposition. Also, the work in [45] introduced topological Slepians, i.e., a class of signals that are maximally concentrated on the topological domain and perfectly localized on the spectral domain. However, to the best of our knowledge, strategies to learn dictionaries for sparse representation of signals defined over more general topological domains are still missing in the current literature, and represent the main objective of investigation in this work. Contributions. In this paper, leveraging formal principles from algebraic topology [47], we propose a novel class of learnable dictionaries for topological signals that are computationally efficient and explicitly incorporate topological structures. Building upon our preliminary study [2] and extending the graph-based approach in [40] to regular cell complexes, we employ Hodge theory to embed the underlying geometric structure into the dictionaries. Specifically, the dictionaries are designed as concatenations of sub-dictionaries, parameterized as polynomials of the Hodge Laplacians that leads to localized spectral topological filter frames. This design simultaneously exploits information redundancy through overparameterization, leverages the symmetry properties inherent in cell complex filtering, and offers provable bounds of the resulting frame operators. We consider different parametrizations of Hodge-aware topological dictionaries, leading to a trade-off between performance and complexity. The topological domain itself is only partially known: We assume perfect knowledge of the lower connectivity within the cell complex representing the data, while the upper Laplacian structure is inferred through a task-driven learning process designed to optimize the underlying domain for enhanced performance in sparse representation. The problem is mathematically cast as the joint optimization of (upper) topological structure, dictionary parameters, and sparse representation to minimize a data fitting term under topological constraints on the dictionary structure. To cope with the complexity of the resulting non-convex problem, we introduce an efficient alternating optimization procedure that proceeds iteratively by decomposing the formulation into sub-problems that are easier to solve and control. Finally, we show the performance of the proposed methodology over both synthetic data and real traffic flows, illustrating the compression capabilities, the topology inference performance, and the comparison with other available approaches. To summarize, the main contributions of this paper are the following:

- • We introduce a novel class of localized spectral topological filter frames, designed to tailor spectral filter patterns to specific regions of the cell complex. Furthermore, we derive theoretical frame bounds for the proposed topological dictionaries, guaranteeing their robustness and applicability.
- • We propose the first method for topological dictionary learning, which jointly learns the upper Laplacian structure of the cell complex domain, the parameters of the topological filters composing the dictionary, and the sparse representation from available training signals.
- • We propose two iterative optimization procedures to address the non-convex dictionary learning problem by alternately solving simpler sub-problems. The first procedure employs orthogonal matching pursuit (OMP) for sparse coding, quadratic programming (QP) for optimizing the dictionary coefficients, and a greedy search algorithm to identify the cells present in the complex. The second procedure can be regarded as a relaxed variant of the first, in which the greedy search step is replaced by a proximal gradient descent algorithm for topology inference.
- • We demonstrate the advantages of the proposed methodologies on both synthetic datasets and real-world traffic flows. Our approach outperforms existing methods that rely solely on graph-based information or analytical topological dictionaries, showcasing its superior effectiveness and versatility.

Outline. This paper is structured as follows: Section II reviews essential mathematical tools from topological signal processing, establishing the necessary foundation. Section III introduces localized spectral topological filter frames and their mathematical properties. Section IV formulates the proposed topological dictionary learning problem, while Section V presents its algorithmic solutions. Section VI provides numerical results demonstrating the effectiveness of the proposed methods. Finally, Section VII concludes with a summary of findings and insights.

Notation. Scalar, column vector, and matrix variables are indicated by plain letters $a$, bold lowercase letters $\mathbf{a}$, and bold uppercase letters $\mathbf{A}$, respectively. $a(i)$ is the $i$-th element of vector $\mathbf{a}$, $[\mathbf{A}]_{i,j}$ is the $(i,j)$-th element of $\mathbf{A}$, $[\mathbf{A}]_{i}$ is the $i$-th row of $\mathbf{A}$, $[\mathbf{A}]^{i}$ is the $i$-th column of $\mathbf{A}$, and $\lambda_{MAX}(\mathbf{A})$ denotes the largest eigenvalue of $\mathbf{A}$. $\mathbf{I}$ is the identity matrix, $\mathbf{1}$ is the vector of all ones, and $\mathbf{1}_{\mathcal{S}}$ is a vector with ones at the indices in $\mathcal{S}$ and zeros elsewhere. $\textrm{im}(\cdot)$, $\textrm{ker}(\cdot)$, and $\text{supp}(\cdot)$ denote the image, the kernel, and the support of a matrix, respectively; $\oplus$ is the direct sum of vector spaces, and $\otimes$ denotes the Kronecker product. $\{\mathbf{a}_{k}\}_{k=1}^{K}$ and $\{\mathbf{A}_{k}\}_{k=1}^{K}$ are the collection of $K$ vectors and matrices, respectively. Other specific notation is defined along the paper, if needed.

## II Background on Topological Signal Processing

In this section, we review the necessary topological signal processing tools. Our focus is on regular cell complexes, fairly general combinatorial topological spaces able to model a wide class of higher-order hierarchical interactions [47].

Definition 1 (Regular Cell Complex). A regular cell complex is a topological space $\mathcal{X}$ together with a partition $\{\mathcal{X}_{\sigma_{i}}\}_{\sigma_{i}\in\mathcal{P}_{\mathcal{X}}}$ of subspaces $\mathcal{X}_{\sigma_{i}}$ of $\mathcal{X}$ called cells, where $\mathcal{P}_{\mathcal{X}}$ is the indexing set of $\mathcal{X}$, such that [48]:

1. 1. For each $c$ $\in$ $\mathcal{X}$, every sufficient small neighborhood of $c$ intersects finitely many $\mathcal{X}_{\sigma_{i}}$;
2. 2. For all $\sigma_{i}$,$\sigma_{j}$ we have that $\mathcal{X}_{\sigma_{i}}$ $\cap$ $\overline{\mathcal{X}}_{\sigma_{j}}$ $\neq$ $\varnothing$ iff $\mathcal{X}_{\sigma_{i}}$ $\subseteq$ $\overline{\mathcal{X}}_{\sigma_{j}}$, where $\overline{\mathcal{X}}_{\sigma_{j}}$ is the closure of the cell $\sigma_{j}$;
3. 3. Every $\mathcal{X}_{\sigma_{i}}$ is homeomorphic to $\mathbb{R}^{k}$ for some $k$;
4. 4. For every $\sigma_{i}$ $\in$ $\mathcal{P}_{\mathcal{X}}$ there is a homeomorphism $\phi$ of a closed ball in $\mathbb{R}^{k}$ to $\overline{\mathcal{X}}_{\sigma_{i}}$ such that the restriction of $\phi$ to the interior of the ball is a homeomorphism onto $\mathcal{X}_{\sigma_{i}}$.

Condition 2 implies that the indexing set $\mathcal{P}_{\mathcal{X}}$ has a poset structure, given by $\sigma_{i}$ $\leq$ $\sigma_{j}$ iff $\mathcal{X}_{\sigma_{i}}$ $\subseteq$ $\overline{\mathcal{X}}_{\sigma_{j}}$, and we say that $\sigma_{i}$ bounds or is incident to $\sigma_{j}$. This is known as the face poset of $\mathcal{X}$. The regularity condition 4 implies that all of the topological information about $\mathcal{X}$ is encoded in the poset structure of $\mathcal{P}_{\mathcal{X}}$. Then, a regular cell complex can be identified with its face poset. For this reason, from now on we will indicate the cell $\mathcal{X}_{\sigma_{i}}$ with its corresponding face poset element $\sigma_{i}$. The dimension $\textrm{dim}(\sigma_{i})$ of a cell $\sigma_{i}$ is $k$, we call it a $k-$cell and denote it with $\sigma_{i}^{k}$. The order of a cell complex is the largest dimension of any of its cells and we denote an order $K$ regular cell complex with $\mathcal{X}_{K}$. Regular cell complexes can be described via a boundary relation consistent with the partial order in Definition 1.

Definition 2 (Boundary Relation). We write $\sigma_{i}$ $\prec$ $\sigma_{j}$ iff $\dim({\sigma_{i}})$ $\leq$ $\dim({\sigma_{j}})$ and there is no $\sigma_{p}$ s.t. $\sigma_{i}$ $\leq$ $\sigma_{p}$ $\leq$ $\sigma_{j}$.

In other words, Definition 2 states that the boundary of a cell $\sigma_{j}^{k}$ of dimension $k$ is the set of all cells of dimension $k-1$ bounding $\sigma_{j}^{k}$.

Definition 3 ($k$-skeleton).The k-skeleton of a regular cell complex $\mathcal{X}$ is the subcomplex of $\mathcal{X}$ consisting of cells of dimension at most $k$.

**Fig. 1:** Hierarchical gluing, starting from a set of nodes and deriving edges (center) and polygons (right) as $1$- and $2$-cells.

Cell Complexes via Hierarchical Gluing. Very often, regular cell complexes are constructed through a hierarchical gluing procedure starting from a finite set of vertices $\mathcal{V}$ [48]. In this case, a cell complex of order one $\mathcal{X}_{1}$ is equivalent to a graph, as it is made by the set $\mathcal{V}$ of 0-cells –the vertices– and a set $\mathcal{E}$ of 1-cells –pairs of vertices, i.e., the edges–. There are several possible ways to define 2-cells –that we refer to as polygons and we collect in a set $\mathcal{P}$– to obtain a cell complex of order two $\mathcal{X}_{2}$ [49]. For example, polygons can be attached to the/a set/subset of simple/induced cycles of the underlying graphs, i.e. the 1-skeleton of $\mathcal{X}_{2}$, as shown in Fig. 1. Cells of order greater than 2 can be defined using the same gluing procedure [50, 47], but there is usually little interest in them.

The set of $k$-cells in $\mathcal{X}_{K}$ is denoted by ${\cal D}_{k}:=\{\sigma_{i}^{k}:\sigma_{i}^{k}\in\mathcal{X}_{K}\}$, with $|{\cal D}_{k}|=N_{k}$. In the case of a cell complex of order two $\mathcal{X}_{2}$, we then have ${\cal D}_{0}={\cal V}$, ${\cal D}_{1}={\cal E}$, and ${\cal D}_{2}={\cal P}$.

Definition 4 (Topological Signals). A $k$-topological signal $\mathbf{y}_{k}$ over a $K$-th order regular cell complex $\mathcal{X}_{K}$ is defined as a collection of mappings from the set of all $k$-cells contained in the complex to real numbers:

$$
\mathbf{y}_{k}=[y_{k}(\sigma^{k}_{1}),\ldots,y_{k}(\sigma^{k}_{i}),\ldots,y_{k}(\sigma^{k}_{N_{k}})]\in\mathbb{R}^{N_{k}},
$$

(1)

where $\mathbf{y}_{k}:\mathcal{D}_{k}\rightarrow\mathbb{R}$. In the case of a cell complex of order two $\mathcal{X}_{2}$, we then have node, edge, and polygon signals $\mathbf{y}_{0}$, $\mathbf{y}_{1}$, $\mathbf{y}_{2}$, respectively, determined by the corresponding mappings:

$$
y_{0}:{\cal V}\rightarrow\mathbb{R},\qquad y_{1}:{\cal E}\rightarrow\mathbb{R},\qquad y_{2}:{\cal P}\rightarrow\mathbb{R}.
$$

(2)

Algebraic Representation. The structure of a cell complex ${\cal X}_{K}$ is fully described by the set of its incidence matrices $\mathbf{B}_{k}$, $k=1,\ldots,K$, given a reference orientation [51]. Although orienting cells is not mathematically trivial, it is only a "bookkeeping matter" [52]. For this reason, here we assume that a reference orientation of the complex is given, and detailed explanations can be found in [50, 52]. The incidence matrices reflect the boundary relation from Definition 2, i.e., the non-zero entries of $\mathbf{B}_{k}$ establish which $k$-cells are incident to which $(k-1)$-cells. We use the notation $\sigma^{k-1}_{i}\sim\sigma^{k}_{j}$ to indicate two cells with the same orientation, and $\sigma^{k-1}_{i}\sim\sigma^{k}_{j}$ to indicate that they have opposite orientation. Mathematically, the entries of $\mathbf{B}_{k}$ are defined as follows:

$$
\big[\mathbf{B}_{k}\big]_{i,j}=\left\{\begin{array}[]{rll}0,&\text{if}\;\sigma^{k-1}_{i}\not\prec\sigma^{k}_{j}\\
1,&\text{if}\;\sigma^{k-1}_{i}\prec\sigma^{k}_{j}\;\text{and}\;\sigma^{k-1}_{i}\sim\sigma^{k}_{j}\\
-1,&\text{if}\;\sigma^{k-1}_{i}\prec\sigma^{k}_{j}\;\text{and}\;\sigma^{k-1}_{i}\not\sim\sigma^{k}_{j}\\
\end{array}\right..
$$

(3)

In the case of a cell complex of order two $\mathcal{X}_{2}$, we have two incidence matrices $\mathbf{B}_{1}\in\mathbb{R}^{N_{0}\times N_{1}}$ and $\mathbf{B}_{2}\in\mathbb{R}^{N_{1}\times N_{2}}$. From the incidence information, we can build the Hodge Laplacian matrices [51], of order $k=0,\ldots,K$, as follows:

$$
\displaystyle\mathbf{L}_{0}=\mathbf{B}_{1}\mathbf{B}_{1}^{T},
$$

(4)

$$
\displaystyle\mathbf{L}_{k}=\underbrace{\mathbf{B}_{k}^{T}\mathbf{B}_{k}}_{\mathbf{L}_{k}^{(d)}}+\underbrace{\mathbf{B}_{k+1}\mathbf{B}_{k+1}^{T}}_{\mathbf{L}_{k}^{(u)}},\;k=1,\ldots,K-1,
$$

(5)

$$
\displaystyle\mathbf{L}_{K}=\mathbf{B}_{K}^{T}\mathbf{B}_{K}.
$$

(6)

**Fig. 2:** In the left panel, the blue edges are lower-adjacent to the edge $(1,4)$, while the right panel displays the red edges, which are upper-adjacent to the same edge. We denote the lower and upper neighborhoods of the edge $(1,4)$ by $\mathcal{N}^{(d)}_{(1,4)}$ and $\mathcal{N}^{(u)}_{(1,4)}$, respectively.

Cell Complex Adjacencies. All Laplacian matrices in (5) of intermediate order, i.e. $k=1,\ldots,K-1$, contain two terms: the first term $\mathbf{L}^{(d)}_{k}$, also known as lower Laplacian, encodes the lower adjacency of $k$-cells; the second term $\mathbf{L}_{k}^{(u)}$, also known as upper Laplacian, encodes the upper adjacency of $k$-cells. In particular, we say that two $k$-cells are upper adjacent if they are both incident to the same $k+1$-cell, while they are lower adjacent if they are both bounded by the same $k-1$-cell. Thus, for example, two edges are lower adjacent if they share a common vertex, whereas they are upper adjacent if they are sides of a common polygon, as we show in Fig. 2. Note that the vertices of a graph can only be upper adjacent if they are incident to the same edge. This is why the Laplacian $\mathbf{L}_{0}$ contains only one term, and it is the usual graph Laplacian.

Hodge Decomposition Hodge Laplacians admit a Hodge decomposition, stating that the signal space associated with each cell of order $k$ can be decomposed as the direct sum of the following three orthogonal subspaces [53]:

$$
\mathbb{R}^{N_{k}}=\text{im}(\mathbf{B}_{k}^{T}\big)\oplus\text{im}\big(\mathbf{B}_{k+1}\big)\oplus\text{ker}\big(\mathbf{L}_{k}\big).
$$

(7)

The dimensions of $\text{ker}(\mathbf{L}_{k})$ are also known as Betti numbers of order $k$: $\text{ker}(\mathbf{L}_{0})$ is the number of connected components of the underlying graph, $\text{ker}(\mathbf{L}_{1})$ is the number of holes, $\text{ker}(\mathbf{L}_{2})$ is the number of cavities, and so on [54]. As a consequence of (7), every signal $\mathbf{y}_{k}$ of order $k$ can be decomposed as:

$$
\mathbf{y}_{k}=\mathbf{B}_{k}^{T}\,\mathbf{y}_{k-1}+\mathbf{B}_{k+1}\,\mathbf{y}_{k+1}+\widetilde{\mathbf{y}}_{k}.
$$

(8)

In the case $k=1$, we refer to $\mathbf{B}_{k}^{T}\,\mathbf{y}_{k-1}$, $\mathbf{B}_{k+1}\,\mathbf{y}_{k+1}$ and $\widetilde{\mathbf{y}}_{k}$ as the irrotational, solenoidal, and harmonic component of $\mathbf{y}_{k}$, respectively. The Hodge decomposition reserves an intuitive interpretation for edge signals $\mathbf{y}_{1}$, as described in [12, 50].

Spectral Domain and Filters. When considering graphs, the graph Fourier transform [55, 56] is defined as the projection of node signals onto the basis of the eigenvectors of the graph Laplacian in (4). It is possible to define a cell complex Fourier transform following similar arguments [50].

Definition 5 (Topological Fourier Transform). Denoting the eigendecomposition of the $k$-th order Hodge Laplacian $\mathbf{L}_{k}=\mathbf{U}_{k}\mathbf{\Lambda}_{k}\mathbf{U}_{k}^{T}$, the Topological Fourier Transform (TFT) of a $k$-topological signal $\mathbf{y}_{k}$ is the projection of the signal onto the basis of the eigenvectors of $\mathbf{L}_{k}$ [50], i.e.,

$$
\hat{\mathbf{y}}_{k}=\mathbf{U}^{T}_{k}\mathbf{y}_{k}.
$$

(9)

We refer to the eigenvalue domain of the TFT as the frequency domain (or spectrum). A consequence of the Hodge decomposition in (8) is that the eigenvectors belonging to $\mathbf{im}(\mathbf{L}_{k}^{(d)})$ are orthogonal to those belonging to $\mathbf{im}(\mathbf{L}_{k}^{(u)})$ for all $k=1,\cdots,K-1$. The existence of a well-defined frequency domain enables the possibility of filtering topological signals.

Definition 6 (Cell Complex FIR Filters). A Cell Complex FIR Filter $\mathbf{H}\in\mathbb{R}^{N\times N}$ for a $k$-th order topological signal $\mathbf{y}_{k}$ is a polynomial of the $k$-th Hodge Laplacian $\mathbf{L}_{k}$ [52], i.e.:

$$
\mathbf{H}\mathbf{y}_{k}=\sum_{j=0}^{J}h_{j}(\mathbf{L}_{k})^{j}\mathbf{y}_{k},
$$

(10)

where $J$ is a positive integer and $\mathbf{h}=\{h_{j}\}_{j=0}^{J}\in\mathbb{R}^{(J+1)}$ is the vector containing the filter coefficients. We can explicitly leverage the Hodge decomposition of the $k$-th order Laplacian into its upper and lower components to define the more flexible version of Cell Complex FIR Filter introduced in [50]:

$$
\mathbf{H}\mathbf{y}_{k}=\left(\sum_{j=1}^{J}\Big(h^{(d)}_{j}(\mathbf{L}^{(d)}_{k})^{j}+h^{(u)}_{j}(\mathbf{L}^{(u)}_{k})^{j}\Big)+h^{(id)}\mathbf{I}\right)\mathbf{y}_{k},
$$

(11)

where three different sets of filter coefficients $\mathbf{h}^{(d)}=[h_{1}^{(d)},\cdots,h_{J}^{(d)}]\in\mathbb{R}^{J}$, $\mathbf{h}^{(u)}=[h_{1}^{(u)},\cdots,h_{J}^{(u)}]\in\mathbb{R}^{J}$, and $h^{(id)}$ are used to filter the signal based on its rotational, solenoidal, and harmonic components, respectively.

Please notice that the Cell Complex FIR filters in (11) are localized shift operations that replace a signal value at each $k$-cell with a weighted sum (by the filter coefficients) of the linear combinations of the signal values over the lower and upper $j$-hop adjacencies of the $k$-cell, encoded in the $j$-th powers $(\mathbf{L}^{(d)}_{k})^{j}$ and $(\mathbf{L}^{(u)}_{k})^{j}$, respectively, up to order $J$. In the next section, we will leverage this feature to define localized topological spectral frames, being key objects for our dictionary learning framework that we will present in Section IV.

## III Localized Topological Spectral Frames

In this section, we leverage the Topological Fourier Transform (TFT) from (9) to build localized, overcomplete, and parametric dictionaries guaranteed to be frames for the corresponding topological signal spaces [57].

Remark. From now on, we will use a simplified notation for the sake of clarity. In particular, given that there is no risk of incurring a loss of generality, we will drop the order subscript $k$ whenever there is no risk of ambiguity. For example, we will refer to a $k$-topological signal $\mathbf{y}_{k}\in\mathbb{R}^{N_{k}}$ simply as "topological signal" and denote it with $\mathbf{y}\in\mathbb{R}^{N}$.

Signal Translation on Cell Complexes. Given a cell complex $\mathcal{X}_{K}$ and a topological signal $\mathbf{y}$, we rewrite the $l$-th frequency component $\hat{y}(l)$ of $\mathbf{y}$ from (9) as: $\hat{y}(l)=\mathbf{u}^{H}_{l}\mathbf{y}=\sum_{m=1}^{N}y(m)u^{*}_{l}(m),$ $l=1,\ldots,N$, where $\mathbf{u}_{l}$ is the $l$-th eigenvector of the $k$-th Hodge Laplacian $\mathbf{L}$. The $m$-th component of $\mathbf{y}$ is given by: $y(m)=\sum_{l=1}^{N}\hat{y}(l)u_{l}(m)$, $m=1,\ldots,N$. Generalizing [40], we now constructively motivate the choice of using cell complex FIR filters as in (11) to design overcomplete dictionaries for sparse representation.

Definition 7 (Generalized Translation Operator). Given a topological signal $\mathbf{g}$, we define the generalized translation operator $\mathbf{T}_{m}\in\mathbb{R}^{N\times N}$ centered at the $m$-th cell as:

$$
\mathbf{T}_{m}\mathbf{g}=\sqrt{N}\sum_{l=1}^{N}\hat{g}(l)u^{*}_{l}(m)\mathbf{u}_{l},
$$

(12)

$m=1,\ldots,N$, where $\hat{\mathbf{g}}=\mathbf{U}^{T}\mathbf{g}$ can be interpreted as a kernel that controls the localization of the translation $\mathbf{T}_{m}\mathbf{g}$ around the $m$-th cell. As a consequence, we could design a smooth kernel $\hat{\mathbf{g}}$ arbitrarily localized around a cell $m$. Polynomials of the eigenvalues of the Hodge Laplacians are instrumental for this aim, as they are localized, and their order $J$ controls for their smoothness. Let us denote the set of eigenvalues of $\mathbf{L}^{(d)}$ and $\mathbf{L}^{(u)}$ with $\mathcal{F}^{(d)}$ and $\mathcal{F}^{(u)}$, respectively. Thus, following similar arguments to (11), we define the kernel as:

$$
\displaystyle\hat{g}(m) \displaystyle=\bigg(\sum_{j=1}^{J}\lambda_{m}^{j}\Big(h^{(u)}_{j}\,\mathbb{I}(\lambda_{m}\in\mathcal{F}^{(u)})
$$

$$
\displaystyle\quad\quad+h^{(d)}_{j}\,\mathbb{I}(\lambda_{m}\in\mathcal{F}^{(d)})\Big)+h^{(id)}\bigg),
$$

(13)

$m=1,\ldots,N$, where $\mathbb{I}$ denotes the indicator function.

Complete Parametric Dictionaries. The properties of localization and smoothness make each vector as in (12) with polynomial kernels as in (13) a reasonable choice for an atom of a dictionary [40]. We then define a complete parametric dictionary for topological signals as a stack of translations, one per each cell. Formally, we write in matrix form:

$$
\displaystyle[ \displaystyle\mathbf{T}_{1},\dots,\mathbf{T}_{N}]\mathbf{g}=
$$

$$
\displaystyle=\sqrt{N}\mathbf{U}_{k}\bigg(\sum_{j=1}^{J}\Big(h^{(u)}_{j}(\mathbf{\Lambda}_{k}^{(u)})^{j}+h^{(d)}_{j}(\mathbf{\Lambda}_{k}^{(d)})^{j}\Big)+h_{i}^{(id)}I\bigg)\mathbf{U}_{k}^{T}
$$

$$
\displaystyle=\sqrt{N}\Big(\sum_{j=1}^{J}\Big(h^{(d)}_{j}(\mathbf{L}^{(d)}_{k})^{j}+h^{(u)}_{j}(\mathbf{L}^{(u)}_{k})^{j}\Big)+h^{(id)}\mathbf{I}\Big),
$$

(14)

where $\mathbf{g}=\mathbf{U}\mathbf{\hat{g}}$ and $\mathbf{\hat{g}}$ is as in (13). It is evident that, up to a multiplicative constant, (14) represents a cell complex FIR filter, i.e., $[\mathbf{T}_{1},\dots,\mathbf{T}_{N}]\mathbf{g}=\sqrt{N}\mathbf{H}$, with $\mathbf{H}$ as in (11).

Overcomplete Parametric Dictionaries. As such, an overcomplete parametric dictionary can be defined as a concatenation of $M$ complete parametric dictionaries, i.e., of $M$ scaled cell complex FIR filters as in (11), each having a different set of filters coefficients. Formally, an overcomplete parametric dictionary for topological signals is defined as:

$$
\displaystyle\mathbf{D} \displaystyle=\sqrt{N}[\mathbf{H}_{1},\cdots,\mathbf{H}_{M}]=[\mathbf{D}_{1},\cdots,\mathbf{D}_{M}]\in\mathbb{R}^{N\times MN}
$$

(15)

where $\mathbf{H}_{i}$ in each subdictionary $\mathbf{D}_{i}=\sqrt{N}\mathbf{H}_{i}\in\mathbb{R}^{N\times N}$ is as in (11). We denote the kernel of the $i$-th subdictionary $\mathbf{D}_{i}$ with $\hat{\mathbf{g}}_{i}$, and we collect its coefficients in the vector $\mathbf{h}_{i}=[h_{i}^{(id)};\mathbf{h}_{i}^{(u)};\mathbf{h}_{i}^{(d)}]\in\mathbb{R}^{(2J+1)}$ and the coefficient of the overall dictionary $\mathbf{D}$ in the vector $\mathbf{h}=[\mathbf{h}_{1};...;\mathbf{h}_{M}]\in\mathbb{R}^{(2J+1)M}$. The polynomial parametrization ensures the localization of the atoms in the cell domain, but it does not provide any structure for their frequency representation. Following [40], we then make the following sanity assumptions:

Assumption 1. Each kernel is nonnegative and bounded by a constant $d>0$ in the frequency domain, i.e.:

$$
0\leq\hat{g}_{i}(l)\leq d,\quad i=1,\ldots,M,\quad l=1,\ldots,N.
$$

(16)

This is equivalent to assuming that each subdictionary is positive semi-definite and has a bounded spectral norm:

$$
0\preceq\mathbf{D}_{i}\preceq d\mathbf{I},\quad i=1,\ldots,M.
$$

(17)

Assumption 2. The set of kernels $\{\hat{\mathbf{g}}_{i}\}_{i=1}^{M}$ covers the entire frequency spectrum so that no information is lost, i.e.:

$$
d-\varepsilon\leq\sum_{i=1}^{M}\hat{g}_{i}(l)\leq d+\varepsilon,\quad l=1,\ldots,N,
$$

(18)

where $\varepsilon$ is a small positive constant. This is equivalent to assuming that the sum of all of the sub-dictionaries $\mathbf{D}_{i}$ has the minimum eigenvalue lower-bounded by $d-\varepsilon$, and the maximum eigenvalue upper-bounded by $d+\varepsilon$, i.e.:

$$
(d-\varepsilon)\mathbf{I}\preceq\sum_{i=1}^{M}\mathbf{D}_{i}\preceq(d+\varepsilon)\mathbf{I}.
$$

(19)

These sanity assumptions on the spectral representations of the atoms are required to prove the following theoretical results and, as the reader will notice in the next section, inject prior knowledge about the topological signals to be represented.

###### Lemma 1.

(Topological frames) Given an overcomplete dictionary $\mathbf{D}$ as in (15), if the kernels $\{\hat{\mathbf{g}}_{i}\}_{i=1}^{M}$ are as in (13) and they respect Assumptions 1 and 2, then the atoms of $\mathbf{D}$, form a frame for $\mathbb{R}^{N}$. It then holds:

$$
\frac{(d-\epsilon)^{2}}{M}\lVert\mathbf{y}\rVert_{2}^{2}\leq\sum_{l=1}^{N}\sum_{i=1}^{M}|\langle\mathbf{y},[\mathbf{D}_{i}]^{l}\rangle|^{2}\leq(d+\epsilon)^{2}\lVert\mathbf{y}\rVert_{2}^{2},
$$

(20)

for all topological signal $\mathbf{y}\in\mathbb{R}^{N}$.

Proof. The proof generalizes the approach of [40, Proposition 1] to our topological setup and follows similar steps. ∎

## IV Problem Formulation

In this section, we formulate the topological dictionary learning problem. Given a training set of $T$ $k$-topological signals $\mathbf{Y}=[\mathbf{y}_{1},\ldots,\mathbf{y}_{T}]\in\mathbb{R}^{N\times T}$, we aim to learn an overcomplete dictionary, which can represent the training signals as a sparse linear combination of the atoms. We consider an overcomplete dictionary given by the topological frames in (15), which are parametrized by the vector of filters coefficients $\mathbf{h}\in\mathbb{R}^{(2J+1)M}$. In principle, a full knowledge of the cell complex structure, as defined by the upper and lower Laplacians in (14), is essential for the design of effective dictionaries, as discussed in Sec. III. However, in practical scenarios, it is often reasonable to assume access only to the lower adjacency information — that is, the graph representing the $1$-skeleton of the cell complex — whose structure is captured by the lower Laplacian $\mathbf{L}_{k}^{(d)}$. In contrast, higher-order information, such as the identification of active polygons among all possible induced cycles, is typically unavailable and must be learned from data in a task-specific manner. To this end, let $\mathcal{C}$ denote the set of all induced cycles in the complex (selected up to a certain order). We parametrize the upper Laplacian $\mathbf{L}_{k}^{(u)}$ in (5) using a set of indicator variables $p_{j}\in\{0,1\}$ for each $j\in\mathcal{C}$, which takes the value 1 if the corresponding cycle is an active polygon, and 0 otherwise. In formulas, the upper Laplacian $\mathbf{L}_{k}^{(u)}$ can be written as:

$$
\mathbf{L}_{k}^{(u)}(\mathbf{p})=\sum_{j\in\mathcal{C}}p_{j}\mathbf{b}_{j}\mathbf{b}_{j}^{T},
$$

(21)

where $\{\mathbf{b}_{j}\}_{j=1}^{M}$ are the column vectors of the matrix $\mathbf{B}_{k+1}$ built considering all possible edge-cycle incidence relations; and $\mathbf{p}=[p_{1},\ldots,p_{|\mathcal{C}|}]^{T}\in\{0,1\}^{|\mathcal{C}|}$ is the vector collecting all the polygon indicator variables. Applying (21) to (15), the dictionary $\mathbf{D(h,p)}$ becomes a function of both the filter coefficients $\mathbf{h}$ and the topological structure encoded into $\mathbf{p}$.

The topological dictionary learning problem is formulated as a joint optimization w.r.t. the dictionary coefficients $\mathbf{h}$, the upper Laplacian parameters $\mathbf{p}$, and the sparse signal representation $\mathbf{S}$, aimed at minimizing a regularized data fitting term with respect to available training data $\mathbf{Y}$, while imposing the topological spectral constraints in (17)-(19). Mathematically, the problem can be cast as:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{h,S,p}}{\arg\min}\;\;\|\mathbf{Y-D(h,p)S}\|^{2}_{F}+\gamma\|\mathbf{h}\|^{2}_{2} \mathbf{P}_{0}
$$

(

)

subject to

$$
\displaystyle(a)\;\;\|[\mathbf{S}]^{i}\|_{0}\leq K_{0},\quad i=1,\ldots,T
$$

$$
\displaystyle(b)\;\;0\preceq\mathbf{D}_{i}\preceq d\mathbf{I},\quad i=1,\ldots,M
$$

$$
\displaystyle(c)\;\;(d-\varepsilon)\mathbf{I}\preceq\sum_{i=1}^{M}\mathbf{D}_{i}\preceq(d+\varepsilon)\mathbf{I}
$$

$$
\displaystyle(d)\;\;\mathbf{D}_{i}\;\text{defined as in \eqref{eq:dict_param}},\quad i=1,\ldots,M
$$

$$
\displaystyle(e)\;\;\mathbf{p}\in\{0,1\}^{|\mathcal{C}|}
$$

where constraint (a) imposes sparsity of the signal representation $\mathbf{S}$ limiting the number of non-zero elements of each column to a maximum value $K_{0}$; (b) and (c) impose topological spectral constraints to ensure proper frame bounds (see Lemma 1); (d) defines the parametrization of the topological dictionary structure; finally, (e) introduces discrete constraints on the binary indicator vector $\mathbf{p}$. The data fitting term in the objective of $\mathbf{h}$ is regularized through a weighted $\ell_{2}$ function, with $\gamma>0$ denoting the regularization parameter, aimed at penalizing large values of the filter coefficients, mitigating overfitting, and ensuring numerical stability.

## V Algorithmic solutions

Unfortunately, problem P 0 is non-convex and NP-hard, making it challenging to solve directly. To address this, we must develop an effective algorithmic strategy capable of handling the joint optimization of the three variables, $\mathbf{h}$, $\mathbf{S}$, and $\mathbf{p}$. To this end, we propose an alternating optimization approach, which decomposes the overall problem P 0 into a series of simpler sub-problems. Each sub-problem focuses on optimizing a single variable while keeping the others fixed, thereby facilitating a more tractable solution process. In the sequel, we will describe the sub-problems and the proposed alternating optimization.

### V-A Sub-problem 1: Dictionary coefficients

Fixing the sparse signal representations, $\overline{\mathbf{S}}$, and the upper Laplacian parameters, $\overline{\mathbf{p}}$, problem $\mathbf{P}_{0}$ becomes:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{h}}{\arg\min}\;\;\|\mathbf{Y-D(h,\overline{p})\overline{S}}\|^{2}_{F}+\gamma\|\mathbf{h}\|^{2}_{2} \mathbf{P}_{1}
$$

(

)

subject to

$$
\displaystyle(b)\;\;0\preceq\mathbf{D}_{i}\preceq d\mathbf{I},\quad i=1,\ldots,M
$$

$$
\displaystyle(c)\;\;(d-\varepsilon)\mathbf{I}\preceq\sum_{i=1}^{M}\mathbf{D}_{i}\preceq(d+\varepsilon)\mathbf{I}
$$

$$
\displaystyle(d)\;\;\mathbf{D}_{i}\;\text{defined as in \eqref{eq:dict_param}},\quad i=1,\ldots,M
$$

Problem $\mathbf{P}_{1}$ is a semidefinite program (SDP) that can be solved using standard convex optimization solvers [58]. However, it is well known that the solution of SDPs might become challenging even for problems with a moderate number of variables. Thus, in the following, we recast $\mathbf{P}_{1}$ as a quadratic program (QP).

###### Lemma 2.

Problem $\mathbf{P}_{1}$ can be reformulated as the QP:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{h}}{\arg\min}\;\;\mathbf{h}^{T}\mathbf{Q}\mathbf{h}-\mathbf{r}^{T}\mathbf{h} \mathbf{P}_{1}^{\prime}
$$

(

)

subject to

$$
\displaystyle 0\leq\mathbf{I}_{M}\otimes\mathbf{F}\mathbf{h}\leq d
$$

$$
\displaystyle(d-\varepsilon)\mathbf{1}\leq\mathbf{1}^{T}\otimes\mathbf{F}\mathbf{h}\leq(d+\varepsilon)\mathbf{1}
$$

with the following identifications:

$$
\displaystyle\mathbf{Q} \displaystyle=\sum_{n=1}^{N}\sum_{m=1}^{T}\mathbf{v}_{mn}\mathbf{v}^{T}_{mn}+\gamma\mathbf{I}\;,
$$

(22)

$$
\displaystyle\mathbf{r} \displaystyle=2\sum_{n=1}^{N}\sum_{m=1}^{T}[\mathbf{Y}]_{mn}\mathbf{v}_{mn}\;,
$$

(23)

where each vector $\mathbf{v}_{mn}\in\mathbb{R}^{(2J+1)M}$ is given by

$$
\mathbf{v}_{mn}=[\mathbf{v}^{T}_{1,mn}\,\mathbf{v}^{T}_{2,mn}\,\ldots\,\mathbf{v}^{T}_{M,mn}]^{T}\in\mathbb{R}^{(2J+1)M}
$$

(24)

where

$$
\displaystyle\mathbf{v}_{i,mn}=\left[[\mathbf{I}]_{m}[\overline{\mathbf{S}}_{i}]^{n}\,(\mathbf{v}_{{i,mn}}^{(u)})^{T}\,(\mathbf{v}_{{i,mn}}^{(d)})^{T}\right]^{T}\in\mathbb{R}^{J}
$$

(25)

$$
\displaystyle\mathbf{v}_{{i,mn}}^{(u)}=\left[[\mathbf{L}_{k}^{(u)}(\overline{\mathbf{p}})]_{m}[\overline{\mathbf{S}}_{i}]^{n}\,\ldots\,[(\mathbf{L}_{k}^{(u)}(\overline{\mathbf{p}}))^{J}]_{m}[\overline{\mathbf{S}}_{i}]^{n}\right]^{T}\in\mathbb{R}^{J}
$$

$$
\displaystyle\mathbf{v}_{{i,mn}}^{(d)}=\left[[\mathbf{L}_{k}^{(d)}]_{m}[\overline{\mathbf{S}}_{i}]^{n}\,\ldots\,[(\mathbf{L}_{k}^{(d)})^{J}]_{m}[\overline{\mathbf{S}}_{i}]^{n}\right]^{T}\in\mathbb{R}^{2J+1}
$$

with $\overline{\mathbf{S}}_{i}\in\mathbb{R}^{N\times T}$ denoting the set of rows of $\overline{\mathbf{S}}$ corresponding to the atoms in the $i$-th sub-dictionary $\mathbf{D}_{i}$. Finally, matrix $\mathbf{F}$ for the spectral constraints in $\mathbf{P}_{1}^{\prime}$ reads as:

$$
\displaystyle\mathbf{F} \displaystyle=\left[\mathbf{1};\mathbf{F}^{(u)};\mathbf{F}^{(d)}\right]\in\mathbb{R}^{M\times(2J+1)}\;,
$$

(26)

$$
\displaystyle\mathbf{F}^{(u)} \displaystyle=\begin{bmatrix}\lambda_{1}^{(u)}&(\lambda_{1}^{(u)})^{2}&\ldots&(\lambda_{1}^{(u)})^{J}\\
\lambda_{2}^{(u)}&(\lambda_{2}^{(u)})^{2}&\ldots&(\lambda_{2}^{(u)})^{J}\\
\vdots&\vdots&\ddots&\vdots\\
\lambda_{N}^{(u)}&(\lambda_{N}^{(u)})^{2}&\ldots&(\lambda_{N}^{(u)})^{J}\\
\end{bmatrix},
$$

(27)

$$
\displaystyle\mathbf{F}^{(d)} \displaystyle=\begin{bmatrix}\lambda_{1}^{(d)}&(\lambda_{1}^{(d)})^{2}&\ldots&(\lambda_{1}^{(d)})^{J}\\
\lambda_{2}^{(d)}&(\lambda_{2}^{(d)})^{2}&\ldots&(\lambda_{2}^{(d)})^{J}\\
\vdots&\vdots&\ddots&\vdots\\
\lambda_{N}^{(d)}&(\lambda_{N}^{(d)})^{2}&\ldots&(\lambda_{N}^{(d)})^{J}\\
\end{bmatrix}.
$$

(28)

where $\lambda_{l}^{(u)}=\lambda_{l}\,\mathbb{I}(\lambda_{l}\in\mathcal{F}^{(u)})$ and $\lambda_{l}^{(d)}=\lambda_{l}\,\mathbb{I}(\lambda_{l}\in\mathcal{F}^{(d)})$ for all $l=1,\ldots,N$.

Proof. See Appendix -A. ∎

### V-B Sub-problem 2: Sparse coding

In this case, the sparse representation $\mathbf{S}$ is updated by solving problem P 0, while keeping the dictionary coefficients $\overline{\mathbf{h}}$ and the (upper) topological structure $\overline{\mathbf{p}}$ fixed. Specifically, letting $\overline{\mathbf{D}}=\mathbf{D}(\overline{\mathbf{h}},\overline{\mathbf{p}})$, we obtain:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{S}}{\arg\min}\;\;\|\mathbf{Y-\overline{D}S}\|^{2}_{F} \mathbf{P}_{2}
$$

(

)

subject to

$$
\displaystyle(a)\;\|[\mathbf{S}]^{i}\|_{0}\leq K_{0},\quad i=1,\ldots,T
$$

P 2 is a sparse coding sub-problem that is typically used in compressive sensing to find the best $K_{0}$-sparse approximation of signals [26]. Despite being NP-hard, P 2 can be addressed efficiently using greedy algorithms, with Orthogonal Matching Pursuit (OMP) [59] being a widely adopted approach.

Remark: A key step in the OMP algorithm is dictionary normalization, which ensures a fair selection process among the atoms [60]. Specifically, we address problem P 2 using OMP with an input dictionary $\mathbf{D}_{w}=\overline{\mathbf{D}}\mathbf{W}$, where $\mathbf{W}$ is a diagonal matrix whose elements are the reciprocals of the norms of the columns of $\overline{\mathbf{D}}$. This normalization adjusts the influence of each atom during the selection process. The OMP output, denoted as $\mathbf{S}_{w}$, is then premultiplied by $\mathbf{W}$ to obtain the final sparse representation $\mathbf{S}=\mathbf{W}\mathbf{S}_{w}$. This approach preserves the sparsity pattern of $\mathbf{S}_{w}$ in $\mathbf{S}$, and ensures that $\mathbf{D}_{w}\mathbf{S}_{w}=\overline{\mathbf{D}}\mathbf{S}$.

### V-C Sub-problem 3: Topology learning

Here, we optimize $\mathbf{P}_{0}$ with respect to the upper Laplacian parameters $\mathbf{p}$. Consistent with previous steps, the other two optimization variables, $\overline{\mathbf{h}}$ and $\overline{\mathbf{S}}$, are kept fixed. The resulting sub-problem reads as:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{p}\in\{0,1\}^{|\mathcal{C}|}}{\arg\min}\;\;\|\mathbf{Y-D(\overline{h},p)\overline{S}}\|^{2}_{F} \mathbf{P}_{3}
$$

(

)

Problem P 3 constitutes a non-linear integer programming problem and is NP-hard. To address this computational challenge, we propose two distinct strategies. The first strategy employs a greedy approach to iteratively select the active polygons within the cell complex, while the second strategy addresses Problem P 3 by solving its continuous relaxation. In both cases, we have to carefully regulate the update frequency of the vector $\mathbf{p}$ relative to the other variables, $\mathbf{h}$ and $\mathbf{S}$, to prevent potential issues with domain adaptation. The detailed implementation of the proposed algorithms is presented in the following paragraphs.

Algorithm 1 : Greedy Topology Inference. The rationale behind this first algorithm is simple: starting from the full topology, we iteratively remove polygons in a greedy manner while simultaneously optimizing the dictionary coefficients and sparse representations. The complete procedure is outlined in Algorithm 1, referred to as the Greedy Topological Dictionary Learning (GTDL) algorithm. Specifically, the process begins with a fully active topology, represented by $\mathbf{p}=\mathbf{1}$ (Lines 2-4). With $\mathbf{p}$ held fixed, the algorithm alternates between solving P 1 ′ and P 2 until a convergence criterion is met (Lines 8-11). Once the solutions to P 1 ′ and P 2 are obtained, the algorithm identifies the polygon whose removal yields the largest reduction of a meaningful function $f(\cdot)$ (e.g., the objective function of $\mathbf{P}_{0}$, or the mean-square error over an available test dataset), and this polygon is subsequently deactivated (lines 15-17). The process is repeated until no further benefit is obtained from removing a polygon or until the upper topology becomes empty, i.e., $\mathbf{p}=\mathbf{0}$. While this topology learning strategy has been empirically validated as robust across various sparsity levels in both the topological and signal domains (cf. Sec. VI), its computational cost can be substantial, particularly for high-dimensional cell complexes. A complexity analysis of each subproblem is detailed in the sequel:

- • The resolution of the QP problem in P 1 ′ using any interior-point solver requires $\mathcal{O}\left(\sqrt{m}\,n^{3}\log\left(\frac{1}{\epsilon}\right)\right)$ [61], where $n=(2J+1)M$ denotes the dimensionality of the optimization variable $\mathbf{h}$, $m=\mathcal{O}(M)$ represents the number of constraints, and $\epsilon$ is the tolerance parameter that determines when the algorithm has converged sufficiently close to the optimum. Consequently, the complexity of the QP step is $\mathcal{O}\left(M^{3/2}J^{3}\log\left(\frac{1}{\epsilon}\right)\right)$.
- • For the OMP step defined to handle P 2, a dictionary consisting of $MN$ atoms is constructed, each representing a $k$-topological signal of dimension $N$ (i.e., defined over $N$ $k$-cells of a cell complex). The naive implementation of OMP requires a computational complexity of $\mathcal{O}\Bigl(N(MN)+(MN)K_{0}+NK_{0}^{2}+K_{0}^{3}\Bigr)$ [62].
- • In the greedy step, with $\mathbf{h}$ and $\mathbf{S}$ fixed, the primary computational task is to evaluate a meaningful function such as $f(\mathbf{h},\mathbf{S},\mathbf{p})=\|\mathbf{X}-\mathbf{D}(\mathbf{h},\mathbf{p})\,\mathbf{S}\|_{2}^{2}$ for different candidate modifications of $\mathbf{p}$ at each iteration. It can be shown that the cost of computing $f(\cdot)$ is $\mathcal{O}\left(|\mathcal{C}|N^{2}+JMN^{3}\right)$, where $|\mathcal{C}|$ denotes the number of $(k+1)$-cells (in our numerical experiments, $\mathcal{C}$ represents the set of polygons, i.e., 2-cells). Moreover, since one active component is removed from $\mathbf{p}$ in each iteration, the number of candidate modifications of $\mathbf{p}$ to be evaluated at the $i$-th step is $|\mathcal{C}|-i$. In the worst case, the algorithm performs $|\mathcal{C}|$ iterations, resulting in a total of $\sum_{i=0}^{|\mathcal{C}|}\Bigl(|\mathcal{C}|-i\Bigr)=\mathcal{O}\left(|\mathcal{C}|^{2}\right)$ evaluations. Thus, the overall computational cost of topology inference via greedy search is $\mathcal{O}\left(|\mathcal{C}|^{3}N^{2}+|\mathcal{C}|^{2}JMN^{3}\right)$.

Taking into account that the dimensional hyperparameters $J$ and $M$ and the assumed sparsity $K_{0}$ are typically much smaller than the topological dimensions $|\mathcal{C}|$ and $N$, Algorithm 1 exhibits an overall complexity of $\mathcal{O}\left(|\mathcal{C}|N^{2}I_{\text{max}}+|\mathcal{C}|^{3}N^{2}+|\mathcal{C}|^{2}N^{3}\right)$, scaling cubically both with the number of $(k+1)$-cells and the number of $k$-cells.

**Algorithm 1** : Greedy Topological Dictionary Learning

```algorithm
1:
Inputs:

2:

             𝐘∈ℝM×N\mathbf{Y}\in\mathbb{R}^{M\times N}: Training signals.

3:

             ImaxI_{\text{max}}: Number of iterations (stopping criterion).

4:

             K0K_{0}: Assumed sparsity level.

5:
Outputs:

6:

             𝐡∗\mathbf{h}^{*}: Dictionary coefficients.

7:

             𝐒∗\mathbf{S}^{*}: Sparse representations.

8:

             𝐩∗\mathbf{p}^{*}: Upper Laplacian parameters.

9:
procedure TDL(Inputs)

10:

              Initialize 𝒫←{1,⋯,|𝒞|}\mathcal{P}\leftarrow\{1,\cdots,|\mathcal{C}|\}, and set 𝐩𝒫=𝟏𝒫\mathbf{p}_{\mathcal{P}}=\mathbf{1}_{\mathcal{P}}

11:

              Initialize e​r​r,e​r​r′←∞err,err^{\prime}\leftarrow\infty

12:

              Initialize 𝐡¯\overline{\mathbf{h}}, 𝐒¯\overline{\mathbf{S}} at random.

13:

              while 𝒫≠∅\mathcal{P}\neq\emptyset and e​r​r≥e​r​r′err\geq err^{\prime} do

14:

               Evaluate 𝐋k(u)\mathbf{L}_{k}^{(u)} from 𝒫\mathcal{P} as in (21)

15:

               Set 𝐡[0]=𝐡¯\mathbf{h}^{[0]}=\overline{\mathbf{h}} and 𝐒[0]=𝐒¯\mathbf{S}^{[0]}=\overline{\mathbf{S}}

16:

               for t=0t=0 to ImaxI_{\text{max}} do

17:

                 Get 𝐡[t+1]\mathbf{h}^{[t+1]} from solving

                          P
                          1

                        ′

18:

                 Get 𝐒[t+1]\mathbf{S}^{[t+1]} from solving

                      P
                      2

19:

               end for

20:

               Set 𝐡¯=𝐡[Imax]\mathbf{\overline{h}}=\mathbf{h}^{[I_{\text{max}}]} and 𝐒¯=𝐒[Imax]\mathbf{\overline{S}}=\mathbf{S}^{[I_{\text{max}}]}

21:

               e​r​r←f⁡(𝐡¯,𝐒¯,𝐩𝒫)err\leftarrow f(\mathbf{\overline{h}},\overline{\mathbf{S}},\mathbf{p}_{\mathcal{P}})

22:

               Topology Update (Greedy Search):

23:

               p∗←arg⁡minj∈𝒫​f​(𝐡¯,𝐒¯,𝐩𝒫∖{j})p^{*}\leftarrow\underset{j\in\mathcal{P}}{\arg\min}\;f(\mathbf{\overline{h}},\overline{\mathbf{S}},\mathbf{p}_{\mathcal{P}\setminus\{j\}})

24:

               e​r​r′←f⁡(𝐡¯,𝐒¯,𝐩𝒫∖{p∗})err^{\prime}\leftarrow f(\mathbf{\overline{h}},\overline{\mathbf{S}},\mathbf{p}_{\mathcal{P}\setminus\{p^{*}\}})

25:

               𝒫←𝒫∖{p∗}\mathcal{P}\leftarrow\mathcal{P}\setminus\{p^{*}\} and 𝐩𝒫=𝟏𝒫\mathbf{p}_{\mathcal{P}}=\mathbf{1}_{\mathcal{P}}

26:

              end while

27:
return

28:

              𝐡∗=𝐡¯\quad\mathbf{h}^{*}=\overline{\mathbf{h}}

29:

              𝐒∗=𝐒¯\quad\mathbf{S}^{*}=\overline{\mathbf{S}}

30:

              𝐩∗=𝐩𝒫\quad\mathbf{p}^{*}=\mathbf{p}_{\mathcal{P}}

31:
end procedure
```

**Algorithm 2** : Relaxed Topological Dictionary Learning

```algorithm
1:
Inputs:

2:

             𝐘∈ℝM×N\mathbf{Y}\in\mathbb{R}^{M\times N}: Training signals.

3:

             ImaxI_{\text{max}}: Number of iterations (stopping criterion).

4:

             K0K_{0}: Assumed sparsity level.

5:
Outputs:

6:

             𝐡∗\mathbf{h}^{*}: Dictionary coefficients.

7:

             𝐒∗\mathbf{S}^{*}: Sparse representations.

8:

             𝐩∗\mathbf{p}^{*}: Upper Laplacian parameters.

9:
procedure TDL(Inputs)

10:

              Initialize 𝐩[0]=𝟏¯\mathbf{p}^{[0]}=\underline{\mathbf{1}}

11:

              Initialize 𝐡[0]\mathbf{h}^{[0]}, 𝐒[0]\mathbf{S}^{[0]} at random.

12:

              for t=0t=0 to ImaxI_{\text{max}} do

13:

               Get 𝐡[t+1]\mathbf{h}^{[t+1]} from solving

                          P
                          1

                        ′

14:

               Get 𝐒[t+1]\mathbf{S}^{[t+1]} from solving

                      P
                      2

15:

               𝐩[t+1]←ℋλ[0,1](𝐩[t]−μ∇f(𝐡[t+1],𝐒[t+1],𝐩[t]))\mathbf{p}^{[t+1]}\leftarrow\mathcal{H}^{[0,1]}_{\lambda}\left(\mathbf{p}^{[t]}-\mu\nabla f\left(\mathbf{h}^{[t+1]},\mathbf{S}^{[t+1]},\mathbf{p}^{[t]}\right)\right)

16:

               Evaluate 𝐋k(u)\mathbf{L}_{k}^{(u)} from 𝐩[t+1]\mathbf{p}^{[t+1]} as in (21)

17:

              end for

18:
return

19:

              𝐡∗=𝐡[Imax]\quad\mathbf{h}^{*}=\mathbf{h}^{[I_{\text{max}}]}

20:

              𝐒∗=𝐒[Imax]\quad\mathbf{S}^{*}=\mathbf{S}^{[I_{\text{max}}]}

21:

              𝐩∗=𝐩[Imax]\quad\mathbf{p}^{*}=\mathbf{p}^{[I_{\text{max}}]}

22:
end procedure
```

Algorithm 2 : Relaxed Topology Inference. The greedy selection in Algorithm 1 for solving problem P 3 can be computationally expensive. To mitigate this, we relax the discrete constraint in P 3, reformulating it as a continuous optimization problem with respect to the polygon variable vector $\mathbf{p}$, which we also assume to be sparse. Thus, we obtain the following relaxed problem:

$$
\displaystyle\hskip-22.76228pt\underset{\mathbf{p}\in[0,1]^{|\mathcal{C}|}}{\arg\min}\;\;\|\mathbf{Y-D(\overline{h},p)\overline{S}}\|^{2}_{F}+\lambda G(\mathbf{p}) \mathbf{P}_{3}^{\prime}
$$

(

)

where $G$ is a sparsity-inducing penalty (SIP) function, which can be selected among many possible candidates [26]. We then proceed minimizing $\mathbf{P}_{3}^{\prime}$ by means of a proximal gradient descent algorithm, whose proximal operator is designed to take into account the SIP $G$ and the box constraint. As an example, considering a hard thresholding proximal operator boxed into the interval $[0,1]$, we end up into the following parameter update:

$$
\mathbf{p}^{[t+1]}=\mathcal{H}^{[0,1]}_{\lambda}\left(\mathbf{p}^{[t]}-\mu\nabla f\left(\mathbf{h}^{[t+1]},\mathbf{S}^{[t+1]},\mathbf{p}^{[t]}\right)\right)
$$

(29)

where $\mu>0$ is a constant step-size, and $\mathcal{H}^{[0,1]}_{\lambda}(\cdot)$ reads as:

$$
\displaystyle\mathcal{H}^{[0,1]}_{\lambda}(\mathbf{z})=\operatorname{Prox}^{[0,1]}_{\lambda G}(\mathbf{z}) \displaystyle=\begin{cases}1,&\text{if }z_{i}\geq 1\\
z_{i},&\text{if }\sqrt{2\lambda}\leq z_{i}<1,\\
0,&\text{if }z_{i}<\sqrt{2\lambda},\end{cases}
$$

(30)

with $0<\sqrt{2\lambda}<1$. Other specific designs are clearly possible, but we found (30) very effective in our numerical experiments. The overall procedure is detailed in 2, referred to as the Relaxed Topological Dictionary Learning (RTDL) algorithm. The proposed approach allows to efficiently address the complexity and domain adaptation issues inherent to the greedy version. In particular, it enables uniform frequency updates for the dictionary coefficients (line 5), sparse representations (line 6), and the upper Laplacian (lines 7-9), while controlling the optimization speed for $\mathbf{p}$ via the step size parameter $\mu$. In terms of topology update, Algorithm 2 exhibits a computational complexity of $\mathcal{O}(|\mathcal{C}|N^{3}I_{\text{max}})$, primarily attributable to the gradient evaluation for the update of variable $\mathbf{p}$ executed at line 7. The principal advantage of this second TDL methodology is that it guarantees linear scaling w.r.t. $|\mathcal{C}|$.

## VI Numerical Results

This section evaluates the proposed method’s performance on synthetic and real data, focusing on second-order cell complexes for efficient implementation and visualization while allowing generalization to higher-order domains. We analyze the accuracy-compression trade-off across dictionary parameterizations, assess algorithm convergence, demonstrate topological structure learning, and apply the method to real-world data, showcasing its advantages over existing approaches. The numerical results were obtained using our publicly available online code to ensure reproducibility11 1 Code available at github.com/SPAICOM/topological-dictionary-learning.

### VI-A Accuracy-compression trade-off

In this paragraph, we assess the reconstruction performance of our dictionary learning procedure relative to the number of parameters used to represent the data.

We construct multiple second-order cell complexes to generate synthetic data. First, we build a graph with 40 vertices and 100 edges using the Erdős-Rényi model. From this graph, we probabilistically include 2-cells, defined by induced cycles, with a probability $q_{tr}$, restricting selection to triangular cycles for simplicity. Varying this probability produces different cell complexes that share the same 1-skeleton but differ in the number of triangles. For each resulting cell complex, we generate $10$ datasets, each containing $T=220$ edge signals with fixed sparsity, represented as $\mathbf{Y}=[\mathbf{y}_{1},\ldots,\mathbf{y}_{T}]\in\mathbf{R}^{N\times T}$, where $N=100$ is the number of edges, and the generating function is represented by a second-order Hodge Laplacian polynomial of the corresponding topology. We then divide each dataset into $T_{tr}=150$ training signals and $T_{te}=80$ test signals. Specifically, for each dataset, we generate the Hodge Laplacians and their powers, i.e., $\{(\mathbf{L}^{(d)}_{k})^{1},(\mathbf{L}^{(u)}_{k})^{1},\dots,(\mathbf{L}^{(d)}_{k})^{J},(\mathbf{L}^{(u)}_{k})^{J}\}$. Additionally, we store the corresponding maximum and minimum eigenvalues:

$$
\displaystyle\boldsymbol{\lambda}_{\max}^{(d)}=[\lambda_{\max}^{(d)}\dots(\lambda_{\max}^{(d)})^{J}]^{T},\;\;\boldsymbol{\lambda}_{\min}^{(d)}=[\lambda_{\min}^{(d)}\dots(\lambda_{\min}^{(d)})^{J}]^{T},
$$

$$
\displaystyle\boldsymbol{\lambda}_{\max}^{(u)}=[\lambda_{\max}^{(u)}\dots(\lambda_{\max}^{(u)})^{J}]^{T},\;\;\boldsymbol{\lambda}_{\min}^{(u)}=[\lambda_{\min}^{(u)}\dots(\lambda_{\min}^{(u)})^{J}]^{T}.
$$

We randomly generate the parameters $\mathbf{h}^{(d)},\mathbf{h}^{(u)},h^{(id)}$ for $M$ different sub-dictionaries (cf. Sec. II), normalizing them by the corresponding maximum eigenvalue in $\Lambda_{\max}^{(d)}$ and $\Lambda_{\max}^{(u)}$, respectively. This completes the generation of the topological dictionaries $\mathbf{D}(\mathbf{h},\mathbf{t})$. Now, we randomly generate also the sparse representation $\mathbf{S}$, with each column $[\mathbf{S}]^{i}$ presenting a fixed number of non-zero entries. Finally, we get the topological signals by applying the model as $\mathbf{Y}=\mathbf{D}(\mathbf{h},\mathbf{t})\mathbf{S}$.

To solve problem P 0 from the given dictionary structure and the data $\mathbf{Y}$, we set the control parameters $d$ and $\varepsilon$ as follows. Letting $\mathbf{H}^{(d)}=[\mathbf{h}^{(d)}_{1},\dots,\mathbf{h}^{(d)}_{M}]\in\mathbb{R}^{M\times J}$, $\mathbf{H}^{(u)}=[\mathbf{h}^{(u)}_{1},\dots,\mathbf{h}^{(u)}_{M}]\in\mathbb{R}^{M\times J}$, and $\mathbf{h}^{id}=[h^{(id)}_{1}\dots h^{(id)}_{M}]\in\mathbb{R}^{M}$, we introduce the vectors:

$$
\displaystyle\mathbf{g_{\max}} \displaystyle=\mathbf{H}^{(d)}\boldsymbol{\lambda}_{\max}^{(d)}+\mathbf{H}^{(u)}\boldsymbol{\lambda}_{\max}^{(u)}+\mathbf{h}^{id}
$$

$$
\displaystyle\mathbf{g_{\min}} \displaystyle=\mathbf{H}^{(d)},\boldsymbol{\lambda}_{\min}^{(d)}+\mathbf{H}^{(u)}\boldsymbol{\lambda}_{\min}^{(u)}+\mathbf{h}^{id},
$$

and set $d$ as the maximum entry value of $\mathbf{g_{\max}}$; whereas, $\varepsilon$ is defined as $\varepsilon=\min\{\Delta_{\min},\Delta_{\max}\}$, where:

$$
\Delta_{\max}=d-\sum_{i=1}^{M}[\mathbf{g_{\max}}]_{i},\;\;\Delta_{\min}=\sum_{i=1}^{M}[\mathbf{g_{\min}}]_{i}-d.
$$

(31)

In our case, we set $J=2$ and $M=3$.

**Fig. 3:** NMSE versus number of non-zero coefficients, for different sparse representation strategies.

In the sequel, we assess the sparse representation capabilities of our algorithms for several sparsity levels, highlighting the trade-off between accuracy and signal compressibility. Figure 3 presents the signal reconstruction error for various sparse representation techniques, averaged over 10 datasets of signals. These signals are generated with a fixed number of non-zero coefficients (i.e., 25) and are defined over the edges of a topology containing 70% of the possible triangles. We use a regularization term of $\gamma=10^{-7}$ for all the dictionary learning methods, and a $\lambda=0.045$ for the proximal operator of the RTDL procedure. Given the signal reconstructions of the test set $\mathbf{\widehat{Y}}=[\mathbf{\widehat{y}}_{1},\ldots,\mathbf{\widehat{y}}_{N}]\in\mathbb{R}^{M\times T_{te}}$, the sparse approximation error is evaluated using the Normalized Mean-Squared Error (NMSE), defined as:

$$
\operatorname{NMSE}(\mathbf{Y,\widehat{Y}})=\frac{1}{T_{te}}\sum_{n=1}^{T_{te}}\frac{\|\mathbf{y}_{n}-\mathbf{\hat{y}}_{n}\|^{2}_{2}}{\|\mathbf{y}_{n}\|^{2}_{2}}.
$$

(32)

We evaluate our approach using different dictionary parameterization techniques: (i) the simple topological Fourier Transform [46]; (ii) the Edge Laplacian, which constructs the dictionary from atoms as in (11), ignoring upper topological information (i.e., using only $(\mathbf{L}^{(d)})$; (iii) the joint Hodge Laplacian, which builds the dictionary from filters as in (10), without separating upper and lower components; (iv) the separated Hodge Laplacian strategy, which constructs the dictionary from atoms as in (11); and (v) the proposed GTDL and RTDL strategies outlined in Algorithms 1 and 2. All the methods that do not infer the topological domain assume all triangles are present in the upper Laplacian.

As observed in Fig. 3, learnable dictionaries achieve a significant improvement over the simple topological Fourier Transform [46]. By comparing different dictionary parameterization techniques, Fig. 3 empirically demonstrates that: (i) Lower adjacency information alone has limited representational capability, whereas the proposed dictionary parameterization using higher-order cell FIR filters leads to better signal reconstruction; (ii) Separately parameterizing the upper and lower Laplacians, as in Eq. (11), provides greater flexibility to the algorithm, improving its performance; (iii) Joint learning of the sparse representation and the upper Laplacian structure enhances performance, showing that integrating topology and dictionary learning surpasses conventional topological dictionary learning, even when using the same Separated Hodge Laplacian parameterization; (iv) The proposed approaches defined in Algorithms 1 and 2, respectively, yield comparable performance in terms of signal approximation.

### VI-B Convergence behavior

In this paragraph, we analyze the convergence properties of our dictionary learning procedures. The proposed algorithms demonstrate favorable convergence behavior, driven by the decreasing trend of the objective function in $\mathbf{P}_{0}$ over time. Specifically, every step of the GTDL and RTDL procedures ensures a reduction in the objective value at each iteration. The dictionary coefficient update involves solving the strongly convex problem $\mathbf{P}^{\prime}_{1}$, achieving the minimum objective value while keeping other variables fixed. For GTDL, the topology update is explicitly designed to reduce the objective value at each iteration. Similarly, in RTDL, selecting a sufficiently small step size $\mu$ (smaller than $2/L_{t}$, where $L_{t}$ is the Lipschitz constant of the objective with respect to $\mathbf{t}$) in (29) guarantees a decrease in the objective value at each iteration. Finally, the sparse coding step in $\mathbf{P}_{2}$ is updated using OMP, with the update applied only if it results in a reduction of the objective value; otherwise, the previous $K_{0}$-sparse solution is retained. Since the objective of $\mathbf{P}_{0}$ is coercive and therefore bounded from below, the sequence of algorithm iterates is guaranteed to converge. An example of the convergence behavior of the proposed GTDL and RTDL methods is shown in Fig. 4 (top), considering a sparsity value of $K_{0}=5$ and varying percentages $q_{tr}$ of triangles present in the true topology. As observed in Fig. 4 (top), both methods exhibit a smooth and well-controlled convergence in all tested conditions.

**Fig. 4:** (Top) Objective versus iteration index, for different algorithms and upper topological structure. (Bottom) Topology approximation error versus percentage of triangles in the true topology, for different algorithms and sparsity levels.

**Fig. 5:** Visualization of topology inference performance using the GTDL algorithm, considering three distinct learning scenarios.

### VI-C Topology learning

In this section, we assess the performance of our algorithms to learn the underlying topological domain from data. To this aim, let us introduce a metric of topology estimation performance in terms of error rate:

$$
\operatorname{ErrorRate}:=\frac{R}{|\mathcal{C}|},
$$

(33)

where $R$ represents the number of erroneously inferred polygons, and $|\mathcal{C}|$ is the total number of polygons in the complex. Then, in Fig. 4 (bottom), we illustrate the topology error rate defined in (33), obtained using the proposed GTDL and RTDL methods, as a function of the percentage of triangles in the true underlying topology. The results are averaged over 10 different realizations, and are shown for different sparsity values in the data generation process, specifically $K_{0}=5$ and $K_{0}=15$. As observed in Fig. 4 (bottom), both GTDL and RTDL methods can perfectly infer the true upper topology when the percentage of triangles is sufficiently high. Conversely, as the percentage of triangles in the true topology decreases, the methods begin to introduce errors. Notably, in this more challenging scenario, GTDL outperforms RTDL, albeit at the cost of increased computational complexity. Furthermore, as seen in Fig. 4 (bottom), lower sparsity levels in the true underlying data facilitate topology inference. Interestingly, while a higher number of nonzero coefficients reduces the signal approximation error, it negatively impacts topology inference, exhibiting an inverse trend. This can be explained by the fact that increasing the degrees of freedom in signal representation (i.e., higher values of $K_{0}$) allows multiple topologies to achieve the same reconstruction error more easily, thereby introducing ambiguity in the inference process.

A pictorial example of the results of topology inference with GTDL is shown in Fig. 5, illustrating three different scenarios: (a) The topology contains 20% of triangles, and $K_{0}=5$; (b) The topology contains 50% of triangles, and $K_{0}=5$; (c) The topology contains 20% of triangles, but $K_{0}=15$. The true topologies are depicted in the top row, whereas the inferred ones are shown in the bottom row. The topology inference performance are also expressed in terms of upper Laplacian approximation error $\operatorname{NMSE}(\mathbf{L}^{(u)}_{k},\mathbf{\widehat{L}}^{(u)}_{k})=\frac{\|\mathbf{L}^{(u)}_{k}-\mathbf{\widehat{L}}^{(u)}_{k}\|_{F}}{\|\mathbf{L}^{(u)}_{k}\|_{F}},$ where $\mathbf{\widehat{L}}^{(u)}_{k}$ is the upper Laplacian estimated by the proposed algorithms. Similar to the observations in Fig. 4 (bottom), when a sufficiently large number of true triangles is present and $K_{0}$ is low (see case (b) in Fig. 5), the topology is perfectly recovered. Conversely, when the number of true triangles is reduced (see case (a) in Fig. 5), or when $K_{0}$ is increased (see case (c) in Fig. 5), the topology might be either under- or over-estimated.

### VI-D Application to real data

In this section, we present an empirical evaluation of our proposed topological dictionary learning framework using a real-world dataset. Specifically, we employ a dataset of real edge signals obtained from the German National Research and Education Network, which is operated by the DFN-Verein (DFN) [63]. In this real-world scenario, we analyze a second-order cell complex comprising $50$ vertices, $89$ edges, and $39$ potential polygons. The signals represent traffic data that have been aggregated on a daily basis during February 2005, with each measurement expressed in Mbit/sec and collected from each network link. As a result, we obtain a collection of edge signals denoted by $\mathbf{Y}\in\mathbb{R}^{89\times 28}$. The dataset is partitioned into a training set $\mathbf{Y}_{tr}$ containing $21$ signals and a testing set $\mathbf{Y}_{te}$ comprising $7$ signals. Figure 6 illustrates the sparse representation capabilities of our algorithms in comparison with several analytic-dictionary-based methodologies available in the literaure, including: Topological Slepians [45], Hodgelets [44], Topological Fourier [12], and the classical discrete Fourier transform. As shown in Fig. 7, the proposed GTDL and RTDL methods achieve a significant performance improvement compared to competing strategies. Furthermore, Fig. 7 illustrates the inferred second-order cell complexes derived from the application of the GTDL procedure, for different values of assumed sparsity $K_{0}$ equal to 13, 17, and 21. Interestingly, a consistent set of polygons (depicted in red) appears in all cases shown in Fig. 7, highlighting their significance in representing the signal across different sparsity levels. These findings underscore the effectiveness of our approach in both signal representation and topology inference, thereby validating its potential for real-world applications where precise modeling of complex network structures is essential.

**Fig. 6:** NMSE versus representation coefficients in a real-data scenario, considering different compression algorithms.

## VII Conclusions

In this paper, we introduced a topological dictionary learning framework that exploits the structure of higher-order cell complexes to improve topological signal representation and infer the underlying domain topology. By leveraging Hodge theory, we embed topology into the design of an overcomplete dictionary, ensuring both topological and spectral localization properties. The learning process is formulated as a joint optimization problem over the topological domain, dictionary coefficients, and sparse signal representation, which is efficiently solved through iterative alternating algorithms. Extensive numerical experiments on both synthetic and real datasets demonstrate that the proposed methods yield substantial improvements in signal reconstruction compared to baseline techniques, while simultaneously providing valuable insights into the intrinsic topological structure of the data. Several promising research directions can be explored, including the learning of task-oriented directional topologies, scaling topology inference for large-scale systems, jointly processing multiple topological signals in the spectral domain, and integrating model-based deep learning techniques to enable deep unrolling of iterative topology inference algorithms.

### -A Proof of Lemma 2

The objective function of $\mathbf{P}_{1}$ can be recast as

$$
\displaystyle f(\mathbf{h}) \displaystyle=\|\mathbf{Y-D(h,\overline{p})\overline{S}}\|^{2}_{F}+\gamma\|\mathbf{h}\|^{2}_{2}
$$

$$
\displaystyle\hskip-11.38092pt=\sum_{n=1}^{N}\sum_{m=1}^{T}[\mathbf{Y-D\overline{S}}]^{2}_{mn}+\gamma\|\mathbf{h}\|^{2}_{2}
$$

$$
\displaystyle\hskip-11.38092pt\overset{(a)}{=}\sum_{n=1}^{N}\sum_{m=1}^{T}\Bigg([\mathbf{Y}]_{mn}-\sum_{i=1}^{M}h_{i}^{(id)}\left[\mathbf{I}\overline{\mathbf{S}}_{i}\right]_{mn}
$$

$$
\displaystyle\quad\>+\sum_{i=1}^{M}\sum_{j=1}^{J}h^{(u)}_{ij}\left[(\mathbf{L}^{(u)}_{k})^{j}\overline{\mathbf{S}}_{i}\right]_{mn}
$$

$$
\displaystyle\quad\>+\sum_{i=1}^{M}\sum_{j=1}^{J}h^{(d)}_{ij}\left[(\mathbf{L}^{(d)}_{k})^{j}\overline{\mathbf{S}}_{i}\right]_{mn}\Bigg)^{2}+\gamma\|\mathbf{h}\|^{2}_{2}
$$

$$
\displaystyle\hskip-11.38092pt\overset{(b)}{=}\sum_{n=1}^{N}\sum_{m=1}^{T}([\mathbf{Y}]_{mn}-\mathbf{v}^{T}_{mn}\mathbf{h})^{2}+\gamma\mathbf{h}^{T}\mathbf{h}
$$

$$
\displaystyle\hskip-11.38092pt=\|\mathbf{Y}\|^{2}_{F}-\underbrace{2\sum_{n=1}^{N}\sum_{m=1}^{T}[\mathbf{Y}]_{mn}\mathbf{v}^{T}_{mn}}_{\mathbf{r}}\mathbf{h}\>+
$$

$$
\displaystyle\quad+\mathbf{h}^{T}\underbrace{\left(\sum_{n=1}^{N}\sum_{m=1}^{T}\mathbf{v}_{mn}\mathbf{v}^{T}_{mn}+\gamma\mathbf{I}\right)}_{\mathbf{Q}}\mathbf{h},
$$

where in $(a)$ we used (15), and in $(b)$ we exploited the definitions in (24)-(25). Clearly, $f(\mathbf{h})$ is a strongly convex quadratic function with $\mathbf{Q}$ being positive definite.

**Fig. 7:** Examples of topologies inferred by the GTDL algorithm applied to real data from the DFN network.

Finally, we reformulate constraints $(b)$ and $(c)$ in $\mathbf{P}_{1}$ as affine functions. Constraint $(b)$ is equivalent to

$$
0\leq\hat{g}_{i}(l)\leq d,\quad\forall\,i=1,\ldots,M,\quad l=1,\ldots,N,
$$

(34)

where $\hat{g}_{i}$ represents the kernel parameterized as in (13) corresponding to $\mathbf{D}_{i}$. Defining $\hat{\mathbf{g}}_{i}=\begin{bmatrix}\hat{g}_{i}(1),\ldots,\hat{g}_{i}(N)\end{bmatrix}^{T}$ and leveraging (26)–(28), we obtain

$$
\hat{\mathbf{g}}_{i}=\mathbf{F}\mathbf{h}_{i},
$$

with $\mathbf{h}_{i}\in\mathbb{R}^{2J+1}$ denoting the portion of vector $\mathbf{h}$ associated with the $i$-th dictionary. Consequently, for all $i=1,\ldots,M$, the constraint (17), i.e., $(b)$ in $\mathbf{P}_{1}$, can be compactly cast as:

$$
\mathbf{0}\leq\mathbf{I}_{M}\otimes\mathbf{F}\mathbf{h}\leq d\mathbf{1}.
$$

(35)

By following a similar reasoning, constraint $(c)$ can be reformulated as:

$$
(d-\varepsilon)\,\underline{\mathbf{1}}\leq(\underline{\mathbf{1}}^{T}\otimes\mathbf{F})\,\mathbf{h}\leq(d+\varepsilon)\,\underline{\mathbf{1}}.
$$

(36)

This concludes the proof of Lemma 2.

## References

- [1] E. Calvanese Strinati, P. Di Lorenzo, et al., “Goal-oriented and semantic communication in 6G AI-native networks: The 6G-goals approach,” in Prof. of EuCNC. IEEE, 2024, pp. 1–6.
- [2] C. Battiloro, P. Di Lorenzo, and A. Ribeiro, “Parametric dictionary learning for topological signal representation,” in 31st European Signal Processing Conference (EUSIPCO). IEEE, 2023, pp. 1958–1962.
- [3] D. I Shuman, S. K. Narang, P. Frossard, A. Ortega, and P. Vandergheynst, “The emerging field of signal processing on graphs: Extending high-dimensional data analysis to networks and other irregular domains,” IEEE signal processing magazine, vol. 30, no. 3, pp. 83–98, 2013.
- [4] A. Ortega, P. Frossard, J. Kovačević, J. M. Moura, and P. Vandergheynst, “Graph signal processing: Overview, challenges, and applications,” Proceedings of the IEEE, vol. 106, no. 5, pp. 808–828, 2018.
- [5] E. Isufi, F. Gama, D. I. Shuman, and S. Segarra, “Graph filters for signal processing and machine learning on graphs,” IEEE Transactions on Signal Processing, 2024.
- [6] U. Von Luxburg, “A tutorial on spectral clustering,” Statistics and computing, vol. 17, pp. 395–416, 2007.
- [7] P. Di Lorenzo, S. Barbarossa, and P. Banelli, “Sampling and recovery of graph signals,” 2017.
- [8] S. Agarwal, K. Branson, and S. Belongie, “Higher order learning with graphs,” in Proceedings of the 23rd international conference on Machine learning, 2006, pp. 17–24.
- [9] O. T. Courtney and G. Bianconi, “Generalized network structures: The configuration model and the canonical ensemble of simplicial complexes,” Physical Review E, vol. 93, no. 6, pp. 062311, 2016.
- [10] R. Lambiotte, M. Rosvall, and I. Scholtes, “From networks to optimal higher-order models of complex systems,” Nature physics, vol. 15, no. 4, pp. 313–320, 2019.
- [11] C. Giusti, R. Ghrist, and D. S. Bassett, “Two’s company, three (or more) is a simplex,” Journal of computational neuroscience, vol. 41, no. 1, pp. 1–14, 2016.
- [12] S. Barbarossa and S. Sardellitti, “Topological signal processing over simplicial complexes,” IEEE Trans. on Signal Processing, vol. 68, pp. 2992–3007, 2020.
- [13] M. T. Schaub, Y. Zhu, J.B. Seby, T. M. Roddenberry, and S. Segarra, “Signal processing on higher-order networks: Livin’on the edge… and beyond,” Signal Processing, vol. 187, pp. 108149, 2021.
- [14] M. Robinson, Topological signal processing, vol. 81, Springer, 2014.
- [15] E. Isufi, G. Leus, B. Beferull-Lozano, S. Barbarossa, and P. Di Lorenzo, “Topological signal processing and learning: Recent advances and future challenges,” arXiv preprint arXiv:2412.01576, 2024.
- [16] M. Yang, E. Isufi, Michael T. Schaub, and G. Leus, “Simplicial convolutional filters,” IEEE Transactions on Signal Processing, vol. 70, pp. 4633–4648, 2022.
- [17] T. M. Roddenberry, M. T. Schaub, and M. Hajij, “Signal processing on cell complexes,” in International Conference on Acoustics, Speech and Signal Processing (ICASSP). IEEE, 2022, pp. 8852–8856.
- [18] F. Ji, G. Kahn, and W. P. Tay, “Signal processing on simplicial complexes with vertex signals,” IEEE Access, vol. 10, pp. 41889–41901, 2022.
- [19] M. Coutino, G. V. Karanikolas, G. Leus, and G. B. Giannakis, “Self-driven graph volterra models for higher-order link prediction,” in International Conference on Acoustics, Speech and Signal Processing (ICASSP). IEEE, 2020, pp. 3887–3891.
- [20] D. Leykam and Dimitris G. Angelakis, “Topological data analysis and machine learning,” Adv. in Physics: X, vol. 8, no. 1, pp. 2202331, 2023.
- [21] R. Reinauer, M. Caorsi, and N. Berkouk, “Persformer: A transformer architecture for topological machine learning,” arXiv preprint arXiv:2112.15210, 2021.
- [22] G. Monfardini, “The graph neural network model,” IEEE Transactions on Neural Networks, vol. 20, no. 1, pp. 61–80, 2008.
- [23] M. Papillon, S. Sanborn, M. Hajij, and N. Miolane, “Architectures of topological deep learning: A survey on topological neural networks,” 2023.
- [24] C. Battiloro, I. Spinelli, L. Telyatnikov, M. Bronstein, S. Scardapane, and P. Di Lorenzo, “From latent graph to latent topology inference: Differentiable cell complex module,” preprint arXiv:2305.16174, 2023.
- [25] O. Rioul and M. Vetterli, “Wavelets and signal processing,” IEEE signal processing magazine, vol. 8, no. 4, pp. 14–38, 1991.
- [26] S. Foucart and H. Rauhut, A Mathematical Introduction to Compressive Sensing, Applied and Numerical Harmonic Analysis. Birkhäuser New York, NY, 1 edition, 2013.
- [27] G. Hudson, A. Léger, B. Niss, I. Sebestyén, and J. Vaaben, “Jpeg-1 standard 25 years: past, present, and future reasons for a success,” Journal of Electronic Imaging, vol. 27, no. 4, pp. 040901–040901, 2018.
- [28] P. Priji and R. S. Nair, “An overview survey on various video compressions and its importance,” International Journal of Advanced Engineering, Management and Science, vol. 2, no. 10, pp. 239680, 2016.
- [29] I. Tošić and P. Frossard, “Dictionary learning,” IEEE Signal Processing Magazine, vol. 28, no. 2, pp. 27–38, 2011.
- [30] P. A. Forero, K. Rajawat, and G. B. Giannakis, “Prediction of partially observed dynamical processes over networks via dictionary learning,” IEEE Trans. on Signal Processing, vol. 62, no. 13, pp. 3305–3320, 2014.
- [31] K. Engan, S. O. Aase, and J. H. Husoy, “Method of optimal directions for frame design,” in International Conference on Acoustics, Speech, and Signal Processing. Proceedings. ICASSP99 (Cat. No. 99CH36258). IEEE, 1999, vol. 5, pp. 2443–2446.
- [32] P. Schmid-Saugeon and A. Zakhor, “Dictionary design for matching pursuit and application to motion-compensated video coding,” IEEE Transactions on Circuits and Systems for Video Technology, vol. 14, no. 6, pp. 880–886, 2004.
- [33] M. Aharon, M. Elad, and A. Bruckstein, “K-svd: An algorithm for designing overcomplete dictionaries for sparse representation,” IEEE Transactions on signal processing, vol. 54, no. 11, pp. 4311–4322, 2006.
- [34] B. Mailhé, S. Lesage, R. Gribonval, F. Bimbot, and P. Vandergheynst, “Shift-invariant dictionary learning for sparse representations: extending k-svd,” in 16th European Signal Processing Conference, 2008, pp. 1–5.
- [35] P. Sallee and B. Olshausen, “Learning sparse multiscale image representations,” Advances in neural information processing systems, vol. 15, 2002.
- [36] D. K. Hammond, P. Vandergheynst, and R. Gribonval, “Wavelets on graphs via spectral graph theory,” Applied and Computational Harmonic Analysis, vol. 30, no. 2, pp. 129–150, 2011.
- [37] M. Tsitsvero, S. Barbarossa, and P. Di Lorenzo, “Signals on graphs: Uncertainty principle and sampling,” IEEE Transactions on Signal Processing, vol. 64, no. 18, pp. 4845–4860, 2016.
- [38] H. Behjat, U. Richter, D. Van De Ville, and L. Sörnmo, “Signal-adapted tight frames on graphs,” IEEE Transactions on Signal Processing, vol. 64, no. 22, pp. 6017–6029, 2016.
- [39] D. I. Shuman, “Localized spectral graph filter frames: A unifying framework, survey of design considerations, and numerical comparison,” IEEE Signal Processing Magazine, vol. 37, no. 6, pp. 43–63, 2020.
- [40] D. Thanou, D. I. Shuman, and P. Frossard, “Learning parametric dictionaries for signals on graphs,” IEEE Transactions on Signal Processing, vol. 62, no. 15, pp. 3849–3862, 2014.
- [41] Y. Yankelevsky and M. Elad, “Dual graph regularized dictionary learning,” IEEE Transactions on Signal and Information Processing over Networks, vol. 2, no. 4, pp. 611–624, 2016.
- [42] C. Vincent-Cuaz, T. Vayer, R. Flamary, M. Corneli, and N. Courty, “Online graph dictionary learning,” in International conference on machine learning. PMLR, 2021, pp. 10564–10574.
- [43] R. Boukrab and A. Pagès-Zamora, “Online joint graph topology and dictionary learning for enhanced data representation,” Signal Processing, vol. 225, pp. 109621, 2024.
- [44] T. M. Roddenberry, F. Frantzen, M. T. Schaub, and S. Segarra, “Hodgelets: Localized spectral representations of flows on simplicial complexes,” in International Conference on Acoustics, Speech and Signal Processing (ICASSP). IEEE, 2022, pp. 5922–5926.
- [45] C. Battiloro, P. Di Lorenzo, and S. Barbarossa, “Topological slepians: Maximally localized representations of signals over simplicial complexes,” in International Conference on Acoustics, Speech and Signal Processing (ICASSP). IEEE, 2023, pp. 1–5.
- [46] M. T. Schaub, A. R. Benson, P. Horn, G. Lippner, and A. Jadbabaie, “Random walks on simplicial complexes and the normalized hodge 1-laplacian,” SIAM Review, vol. 62, no. 2, pp. 353–391, Jan 2020.
- [47] L. J. Grady and J. R. Polimeni, Discrete calculus: Applied analysis on graphs for computational science, vol. 3, Springer, 2010.
- [48] J. Hansen and R. Ghrist, “Toward a spectral theory of cellular sheaves,” Journal of Applied and Computational Topology, vol. 3, no. 4, pp. 315–358, 2019.
- [49] C. Bodnar, F. Frasca, Y. Guang Wang, N. Otter, G. Montufar, P. Liò, and M. M. Bronstein, “Weisfeiler and Lehman go topological: Message passing simplicial networks,” in ICLR Workshop on Geometrical and Topological Representation Learning, 2021.
- [50] S. Sardellitti, S. Barbarossa, and L. Testa, “Topological signal processing over cell complexes,” in 55th Asilomar Conference on Signals, Systems, and Computers, 2021, pp. 1558–1562.
- [51] T. E. Goldberg, “Combinatorial Laplacians of simplicial complexes,” Senior Thesis, Bard College, 2002.
- [52] T. Mitchell Roddenberry, Michael T. Schaub, and M. Hajij, “Signal processing on cell complexes,” in International Conference on Acoustics, Speech and Signal Processing (ICASSP). IEEE, 2022, pp. 8852–8856.
- [53] L. Lim, “Hodge Laplacians on graphs,” Siam Review, vol. 62, no. 3, pp. 685–715, 2020.
- [54] B. Eckmann, “Harmonische funktionen und randwertaufgaben in einem komplex,” Comment. Math. Helv., vol. 17, no. 1, pp. 240–255, 1944.
- [55] S. Sardellitti, S. Barbarossa, and P. Di Lorenzo, “On the graph fourier transform for directed graphs,” Journal of Selected Topics in Signal Processing, vol. 11, no. 6, pp. 796–811, 2017.
- [56] A. Sandryhaila and J. M. Moura, “Discrete signal processing on graphs: Graph fourier transform,” in International Conference on Acoustics, Speech and Signal Processing. IEEE, 2013, pp. 6167–6170.
- [57] M. Vetterli, J. Kovačević, and V. K. Goyal, Foundations of signal processing, Cambridge University Press, 2014.
- [58] S. Boyd and L. Vandenberghe, Convex optimization, Cambridge university press, 2004.
- [59] T. T. Cai and L. Wang, “Orthogonal matching pursuit for sparse signal recovery with noise,” IEEE Transactions on Information theory, vol. 57, no. 7, pp. 4680–4688, 2011.
- [60] M. Elad, Sparse and Redundant Representations: From Theory to Applications in Signal and Image Processing, Springer, 2010.
- [61] A. Ben-Tal and A. Nemirovski, Lectures on modern convex optimization: analysis, algorithms, and engineering applications, SIAM, 2001.
- [62] B. L. Sturm and M. G. Christensen, “Comparison of orthogonal matching pursuit implementations,” in Proceedings of the 20th European Signal Processing Conference (EUSIPCO). IEEE, 2012, pp. 220–224.
- [63] S. Orlowski, R. Wess"aly, M. Pi’oro, and A. Tomaszewski, “Sndlib 1.0—survivable network design library,” Networks: An International Journal, vol. 55, no. 3, pp. 276–286, 2010.