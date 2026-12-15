# Stochastic scheduling with Bernoulli-type jobs through policy stratification

## Abstract

This paper addresses the problem of computing a scheduling policy that minimizes the total expected completion time of a set of $N$ jobs with stochastic processing times on $m$ parallel identical machines. When all processing times follow Bernoulli-type distributions, Gupta et al. (SODA ’23) exhibited approximation algorithms with an approximation guarantee $\tilde{\textup{O}}(\sqrt{m})$, where $m$ is the number of machines and $\tilde{\textup{O}}(\cdot)$ suppresses polylogarithmic factors in $N$, improving upon an earlier ${\textup{O}}(m)$ approximation by Eberle et al. (OR Letters ’19) for a special case. The present paper shows that, quite unexpectedly, the problem with Bernoulli-type jobs admits a PTAS whenever the number of different job-size parameters is bounded by a constant. The result is based on a series of transformations of an optimal scheduling policy to a “stratified” policy that makes scheduling decisions at specific points in time only, while losing only a negligible factor in expected cost. An optimal stratified policy is computed using dynamic programming. Two technical issues are solved, namely (i) to ensure that, with at most a slight delay, the stratified policy has an information advantage over the optimal policy, allowing it to simulate its decisions, and (ii) to ensure that the delays do not accumulate, thus solving the trade-off between the complexity of the scheduling policy and its expected cost. Our results also imply a quasi-polynomial $\textup{O}(\,\log N\,)$-approximation for the case with an arbitrary number of job sizes.

## 1 Introduction, Related Work, and Results

This paper treats scheduling $N$ independent non-preemptive jobs on $m$ parallel identical machines to minimize the total completion time of the jobs, which is a basic and classic scheduling problem. It asks to assign jobs to machines and process the jobs on each machine sequentially and without job interruption, so as to minimize $\sum_{j}c_{j}$, where $c_{j}$ is the completion time of job $j$. It is well known to be solvable in polynomial time by scheduling the jobs greedily in the shortest processing time first order [[2](#ref-2)]. The situation gets more realistic, but also more intricate, when the processing times are not known with certainty before starting a job. Clearly, without any knowledge of the processing times, no algorithm can achieve optimal, or even near-optimal schedules. A scheduling model that interpolates between the two extremes no knowledge and full knowledge, is stochastic scheduling [[12](#ref-12), [13](#ref-13), [16](#ref-16)], which is the model considered in this paper. Before explaining the actual contribution of this paper, we next sketch the context and precise setting that is being considered.

#### Stochastic scheduling.

Instead of knowing the processing time of a job $j$ exactly, one assumes it is governed by a random variable $X_{j}$ with known probability distribution. The actual realization of a processing time of a job becomes known only when a job is finished. As usual, we assume independence of $X_{j}$ across the set of jobs. Due to the stochastic input of the scheduling problem, its solution is no longer a schedule, but an object known as non-anticipatory *scheduling policy* [[12](#ref-12)]. It can be defined as a mapping of states to scheduling decisions. A state, at given time $t$, is a “snapshot” of the schedule at time $t$, that is the jobs still in process at time $t$, their remaining processing time distributions, as well as the processing time distributions of the jobs yet unprocessed. A scheduling decision consists of starting an unprocessed job on one of the idle machines, and updating $t$ (if necessary). Note that by independence across jobs, the realizations of processing times of jobs that are finished by time $t$ do not have to be included in the state at time $t$. Being non-anticipatory, the scheduling decisions of a policy may only use information that is available at time $t$, and in particular it must not depend on the realizations of jobs that have not yet been started by time $t$. As the resulting schedule is random, it is natural to minimize its *expected total completion time* $\mbox{\({\mathbb{E}}[\,\sum_{j}C_{j}\,]\)}=\sum_{j}\mbox{\({\mathbb{E}}[\,C_{j}\,]\)}$, where $C_{j}$ is the random variable for $j$’s completion time.

#### Optimal policies and lower bounds.

While the problem with known processing times can be solved in $\textup{O}(\,n\log n\,)$ time, the complexity status of the stochastic counterpart is not yet well understood. For the model considered in this paper, at least the existence of an optimal scheduling policy follows easily because the problem can be modeled as a finite Markov decision process. A more general result in [[12](#ref-12), Theorem 4.2.6] yields the same. However generally speaking, and neglecting details about the precise input encoding of the random variables $X_{j}$, to date there is little evidence showing that stochastic scheduling problems are significantly harder than the special case where the processing times are deterministic. One notable exception is a PSPACE-hardness result for “stochastic scheduling” [[15](#ref-15), Thm. 19.7], however the underlying reduction from stochastic SAT works only for scheduling problems with precedence-constrained jobs, and does not yield lower bounds on the computational complexity of scheduling stochastic jobs that are not precedence related.

There exist some positive results for specific assumptions on the processing time distributions. For example, scheduling jobs with shortest expected processing time first (dubbed SEPT) is optimal for exponential distributions [[3](#ref-3), [24](#ref-24)] and more generally when all distributions $X_{j}$ can be stochastically ordered [[23](#ref-23)]. However, in general the expected performance of SEPT can be a $\Omega{(\,\Delta\,)}$ factor larger than that of an optimal policy [[8](#ref-8)], where $\Delta$ is the largest squared coefficient of variation of the underlying processing time distributions, i.e., $\Delta:=\max_{j}{\mathbb{V}\rm ar}[\,X_{j}\,]/\mbox{\({\mathbb{E}}[\,X_{j}\,]\)}^{2}$. In fact, beyond the above mentioned cases, little is known about how to compute optimal scheduling policies in polynomial time. Note that the above mentioned positive results show optimality of a very simple static list scheduling policy that determines a fixed ordering of the jobs a priori, and this list of jobs is purely based on the given input data $X_{j}$, $j=1,\dots,N$. Policies that determine such a list by computing some priority index per job as a function $f(X_{j})$ of that job alone, and independent of the (number of) other jobs, are also called *index policies*. It is interesting to note that in general, no index policy can perform well for the problem considered in this paper. Indeed, it has been shown in [[4](#ref-4)] that there exist instances with only two different types of jobs with processing times that follow Bernoulli-type distributions so that the expected cost of any index policy exceeds the expected cost of an optimal scheduling policy by a factor at least $\Omega(\,\Delta^{1/4}\,)$. A comparable lower bound also exists for any “fixed assignment” scheduling policy that distributes the set of jobs over the set of machines at time 0. Indeed, there exist simple instances with only one type of stochastic jobs such that the expected cost of any such policy exceeds that of an optimal scheduling policy by a factor $\Omega(\,\Delta\,)$ [[19](#ref-19)]. This shows that an optimal or close-to-optimal scheduling policy has to be adaptive to the realizations of jobs, and testifies to a large adaptivity gap.

#### Approximation and earlier work.

The $\Omega(\,\Delta\,)$ lower bounds for the expected performance of certain list or index scheduling policies match with $\textup{O}(\,\Delta\,)$ upper bounds on the expected performance of approximation algorithms that have been obtained during the past two decades. Following [[14](#ref-14)], for stochastic scheduling one defines an $\alpha$-approximation algorithm as a policy that achieves an expected cost at most $\alpha$ times the expected cost of an optimal scheduling policy, so if $\Pi$ is a scheduling policy and $\Pi^{*}$ is an (unknown) optimal scheduling policy, we require

$$
\sum\nolimits_{j}\mbox{\({\mathbb{E}}[\,C_{j}^{\Pi}\,]\)}\leq\alpha\,\sum\nolimits_{j}\mbox{\({\mathbb{E}}[\,C_{j}^{\Pi^{*}}\,]\)}\,.
$$

Note that this is a comparison to an adversary that is also subject to the same uncertainty about actual processing times, and not the optimal clairvoyant offline solution. There exist positive results also for more general models than the one considered in this paper, such as jobs with weights and/or release dates [[14](#ref-14)], precedence-constrained jobs [[20](#ref-20)], unrelated machines [[19](#ref-19), [1](#ref-1)], and also jobs that may appear online over time [[11](#ref-11), [18](#ref-18), [6](#ref-6), [7](#ref-7), [9](#ref-9), [10](#ref-10)]. All these works give $\textup{O}(\,\Delta\,)$-approximation algorithms, which means that the results are good, e.g., for exponentially distributed processing times where $\Delta=1$, but weak for stochastic scheduling problems with jobs that may have heavy-tailed distributions, hence they are weak also for Bernoulli-type distributions.

There are three notable exceptions that give approximation algorithms with performance guarantees that are independent of the actual processing time distributions. In [[8](#ref-8)] an algorithm is proposed with performance guarantee $\textup{O}(\,\log^{2}N+m\log N\,)$ by defining a clever balance between scheduling jobs with small expected processing time and jobs with high probability of having a very large processing time. Further, there exists a simple list scheduling algorithm with performance guarantee $\textup{O}(\,m\,)$ for the special case when there are two types of jobs only [[4](#ref-4)], namely deterministic jobs with identical processing times and i.i.d. stochastic jobs that follow a Bernoulli-type distribution. The algorithm either schedules all deterministic jobs first, or vice versa, depending on the number of jobs of each type. Note that, because of this dependence on the number of jobs, it is not an index policy and hence does not contradict the $\Omega(\,\Delta^{1/4}\,)$ lower bound for index policies from the same paper. Recently, in [[5](#ref-5)], an algorithm was proposed that achieves a performance guarantee that is even sublinear in $m$, namely $\textup{\~{O}}(\,\sqrt{m}\,)$, where $\textup{\~{O}}(\,\cdot\,)$ suppresses $\textup{poly}(\log N)$ factors. That result holds for scheduling jobs that all follow Bernoulli-type distributions. It is based on the idea to first express the objective in terms of $\log N$ “free times”, which are the points in time when a policy starts to schedule the next of $\log N$ batches of jobs. The approximation algorithm decides how these batches should be defined so as to not differ too much from what the optimal policy does, or rather has to do to be optimal, and schedules jobs within each batch by an index policy.

#### Overview of model and main results.

This paper addresses stochastic scheduling of jobs with Bernoulli-type processing times as in [[4](#ref-4), [5](#ref-5)]. That is, a set of $N$ jobs is to be scheduled on $m$ parallel and identical machines from time $0$ on. Bernoulli-type processing times means that the processing time is not known before starting a job, and a job $j$ has a random processing time $X_{j}$ that either realizes to $x_{j}=p_{j}>0$ or to $x_{j}=0$, with corresponding discrete probabilities $q_{j}$ and $1-q_{j}$, respectively. For brevity, we refer to such jobs as Bernoulli jobs. We refer to parameter $p_{j}$ as a job’s (non-zero) *size*. The probabilities may differ per job, and in particular, the model includes a mix of deterministic and stochastic jobs.

Admittedly, this is a restricted type of distributions, yet is not uncommon also in other contexts of analyzing random service times, e.g. [[17](#ref-17)]. More importantly, Bernoulli-type distributions encompass the core difficulty in scheduling systems with stochastic processing times, namely the uncertainty for how long the next job to be scheduled will block the machine. Once started, however, the realization of the random processing time $X_{j}$ is known with certainty. In that sense, Bernoulli jobs can be seen as a “Vanilla version” of stochastic scheduling. The stochastic nature of processing times generally requires optimal scheduling policies to be adaptive, also for Bernoulli jobs [[22](#ref-22), [19](#ref-19), [4](#ref-4)], which is one of the core problems that rule out many of the known techniques to obtain (close to) optimal scheduling policies.

Despite being a restricted class of distributions, even the problem with Bernoulli jobs has resisted all previous attempts in getting constant-factor approximation algorithms. As discussed earlier, this is true for all previously proposed approximation algorithms for stochastic scheduling, both for general distributions and for Bernoulli jobs. They either fail on inputs where the processing times exhibit a large variance, because the lower bounds used in the analysis are an $\Omega(\Delta)$ factor away from the optimum [[14](#ref-14), [20](#ref-20), [11](#ref-11), [19](#ref-19), [7](#ref-7), [10](#ref-10)], with $\Delta$ being an upper bound on the squared coefficient of variation of the processing times. Or they fail because the analysis uses volume-related arguments in comparison to the optimal policy [[8](#ref-8), [4](#ref-4)], or a more sophisticated adaptation thereof [[5](#ref-5)]. This yields performance guarantees that depend on the number of machines.

So despite many efforts, there is no algorithm known for stochastic scheduling that achieves a constant-factor approximation, not even for problems with only *two* different types of jobs with Bernoulli-type distributions. (Unless one makes additional assumptions on the number of these jobs [[4](#ref-4)].) Our main results are therefore a major leap forward in our understanding of the computational complexity of stochastic scheduling problems.

###### Theorem 1.1.

*There exists a PTAS for stochastic parallel machine scheduling of Bernoulli jobs to minimize the total expected completion times, given that there is a constant upper bound on the number of different size parameters $p_{j}$.*

That means that we show how to compute a (non-anticipatory) scheduling policy in polynomial time that achieves an expected cost at most a factor $(1+\varepsilon)$ more than that of an optimal non-anticipatory scheduling policy, for any $\varepsilon>0$. Moreover, adapting some of the techniques of [[5](#ref-5)], our main result can also be shown to yield the following.

###### Theorem 1.2.

*There exists a quasi-polynomial time algorithm to compute a scheduling policy with performance guarantee $\textup{O}(\,\log N\,)$ for stochastic parallel machine scheduling of Bernoulli jobs to minimize the total expected completion times.*

With the caveat that our result is only quasi-polynomial time, this latter performance bound substantially improves the earlier $\textup{\~{O}}(\,\sqrt{m}\,)$ bound of [[5](#ref-5)], as the latter also includes $\log N$ terms, suppressed by $\textup{\~{O}}(\,\cdot\,)$.

#### Overview of methodological contribution.

Our methodological contribution is conceptually simple, but turns out to be technically demanding. First, it is more or less folklore, due to the discrete character of the scheduling problem, that one can formulate the problem to compute an optimal non-anticipatory scheduling policy $\Pi$ by dynamic programming. This is clearly not polynomial time in general. The basic idea is to restrict the relevant variables in the dynamic program in such a way that this approach becomes polynomial time. In a nutshell, the requirements to get there, is (i) to restrict the number of different size parameters $p_{j}$ to be at most constant, and (ii) to make sure that the number of different machine-load profiles one needs to consider is polynomially bounded. Note that the first assumption is not yet sufficient to yield the second. Therefore, we show that an optimal non-anticipatory scheduling policy $\Pi$ can be transformed to a “stratified” policy $\Pi^{\prime}$ with expected cost at most $(1+\varepsilon)$ more. That stratified policy $\Pi^{\prime}$ starts jobs only at a set of predefined time points, and possibly with a small delay when compared to $\Pi$, so that we can bound the number of different machine-load profiles. This still sounds rather simple, yet the technical challenge lies in the fact that “small delays” need to be defined relative to the sizes of the different jobs, hence can differ by a large (i.e. exponential) amount. That has the effect that we cannot simply “simulate $\Pi$ with some small delays here and there”, but in defining $\Pi^{\prime}$, we fundamentally depart from the order in which the jobs are scheduled. That said, we still have to make sure that the stratified policy $\Pi^{\prime}$, when scheduling any one job, has an information advantage over $\Pi$, meaning that all information about job realizations that $\Pi$ potentially used to make its scheduling decision, is also available for $\Pi^{\prime}$ at the corresponding time. Since too much delay can accumulate and thus exceed the desired bound on the expected cost of $\Pi^{\prime}$, we end up with a rather complex mechanism to ensure the right balance between the information advantage of $\Pi^{\prime}$ over $\Pi$ on the one hand, and the effect of the total delays on the other hand. The result is what we refer to as a structure theorem, namely a transformation of an optimal non-anticipatory policy $\Pi$ to another, stratified non-anticipatory policy $\Pi^{\prime}$ with expected cost not much more. Finally, an optimal stratified non-anticipatory policy, which performs by definition at least as good as $\Pi^{\prime}$, can be computed in polynomial time by using a carefully crafted dynamic programming algorithm.

#### Organization.

The paper starts with fixing notation and collecting some helpful insights on optimal scheduling policies in Section 2. To convey the basic idea of how to transform an optimal policy to a stratified policy, we present the corresponding structure theorem for the simpler special case of two Bernoulli job types in Section 3. Section 4 does the same for a constant number of types, which is technically more involved because of several, nested levels of time points to define the stratified policy $\Pi^{\prime}$. Section 5 discusses how to undo a simplifying assumption that we make in both Sections 3 and 4, namely that the size parameters $p_{j}$ are sufficiently separated. The actual algorithmic solution for both cases is the dynamic program presented in Section 6. Finally, we explain how our results yield a quasi-polynomial-time $\textup{O}(\,\log N\,)$ approximation in Section 7. To improve readability of the paper, some of the technical proofs are omitted in the main text. These can be found in Appendix B.

## 2 Notation and Preliminaries

From this point on, in contrast to the usual indexing of jobs by index $j$, for readability reasons we use $j$ to index job “types” instead, and therefore use $J$ to index the jobs. Hence each job $J\in\{1,\dots,N\}$ has a random *processing time* $X_{J}$ which follows a Bernoulli-type distribution with *size* parameter $p_{J}>0$ and probability $0<q_{J}\leq 1$, which means

$$
X_{J}=\begin{cases}p_{J}&\text{with probability}\ q_{J}\,,\\
0&\text{with probability}\ 1-q_{J}\,.\end{cases}
$$

We refer to these realizations as *long* and *short*, respectively.

We mainly consider the restricted variant in which the $N$ jobs are not all different, but of a smaller number of different job *types* $j\in\{1,\dots,n\}$, such that $p_{J}=p_{J^{\prime}}$ for any two jobs $J,J^{\prime}$ of the same type $j$. We also denote the size parameter of all type-$j$ jobs by $p_{j}$ (and it will be clear from the context whether the subscript is an index of a job or a type). W.l.o.g. we may then assume that different job types have different sizes. Let $N_{j}$ denote the number of jobs of type $j$, and $\mathbf{N}=(N_{1},\dots,N_{n})$ be the corresponding vector, so that $N=\sum_{j}N_{j}$ is the number of jobs. We do *not* require that $q_{J}=q_{J^{\prime}}$ for two jobs $J,J^{\prime}$ of the same type $j$. Specifically, we consider the case with only two different job types as a warm-up case. We always assume that jobs or job types are ordered such that $p_{1}\geq\dots\geq p_{N}$ and $p_{1}>\dots>p_{n}$, respectively. We denote by $m$ the number of machines. Our goal is to compute, in polynomial time, a scheduling policy $\Pi$ to schedule the jobs non-preemptively on $m$ parallel and identical machines that has expected cost

$$
\textup{cost}(\Pi):=\sum\nolimits_{J}\mbox{\({\mathbb{E}}[\,C^{\Pi}_{J}\,]\)}
$$

at most $(1+\varepsilon)$ times the expected cost of an optimal policy $\Pi^{*}$, for any $\varepsilon>0$. Here, $C^{\Pi}_{J}$ is the (random) completion time of job $J$ under policy $\Pi$.

A *scheduling policy* $\Pi$ maps partial schedules together with a decision time $t$ to a scheduling decision at time $t$. It is *non-anticipatory*, which means that the scheduling decision must not be based on realizations of processing times of jobs that have not yet been started at time $t$. The policy may base its decisions on the distribution of the remaining processing times of all jobs that have been started at of before $t$, however. For jobs with Bernoulli distributions, that means that once a job $J$ is started at time $t$, its processing time gets known at time $t$.

Given that the processing times are random, a policy $\Pi$ yields a *stochastic schedule* $\mbox{\({\mathcal{S}}\)}(\Pi)$, which is a distribution over the set of $m$-machine schedules. A stochastic schedule is given by (typically correlated) stochastic *start times* $S_{1},\dots,S_{N}$ next to machine assignment for each job. Note that $C_{J}=S_{J}+X_{J}$. As usual, a statement like the preceding one about random variables should be understood as being true for all realizations, and the *feasibility* of a stochastic schedule refers to the fact that each machine processes at most one job at any time. On several occasions, we first define a stochastic schedule by defining a stochastic start time and a machine assignment for each job $J$, and subsequently argue that there exists a non-anticipatory policy that attains it.

#### Properties of optimal policies.

It is generally not known under which conditions an optimal scheduling policy may be assumed to be *non-idling*, i.e., no machine is left idle unless all jobs have already been started. For the setting with job weights $w_{j}$ and total expected weighted completion time objective, $\sum_{J}w_{J}\mbox{\({\mathbb{E}}[\,C_{J}\,]\)}$, simple examples show that deliberate idling of machines may be necessary to gather information and make optimal scheduling decisions later [[22](#ref-22)]. However, this information gain does not exist in the setting with Bernoulli jobs, because once a job $j$ is started, its realized processing time gets known to be $0$ or $p_{J}$, instantaneously. This implies the following lemma, which is crucial for our approach.

###### Lemma 2.1.

*If processing times follow Bernoulli distributions, an optimal scheduling policy must be non-idling, and in particular it starts jobs only at time $0$ or at completion times of other jobs.*

The second property, namely starting jobs only at time $0$ or at other jobs’ completion times is also known as *elementary* scheduling policies [[12](#ref-12)]. Note that the same proof no longer works once we leave the regime of Bernoulli distributions, because of the potential information gain while processing jobs. In addition, the following lemma from [[5](#ref-5)] exhibits in which order the jobs with identical size parameter $p_{J}$ have to be scheduled. The proof is an exchange argument and can be found (for a slightly weaker statement) in [[5](#ref-5)].

###### Lemma 2.2 (Lemma 2.2 in [[5](#ref-5)]).

*Consider an instance in which processing times follow Bernoulli distributions and some scheduling policy $\Pi$. Let $\Pi^{\prime}$ arise from $\Pi$ by, for each type $j$, reordering jobs $J$ of type $j$ to be started in non-decreasing order of probability $q_{J}$. Then $\mathrm{Cost}(\Pi^{\prime})\leq\mathrm{Cost}(\Pi)$.*

#### Filling.

One approach, which we frequently use, is the following greedy scheduling of a given type of jobs in certain idle periods, which we define here for later reference. First, for different job types $j$, we create “type-$j$ spaces”, i.e., idle periods on one or several machines. Subsequently any such type $j$ space is *filled* by greedily scheduling jobs of type $j$ in it.

###### Definition 2.3 (Filling).

*A type-$j$ space is an idle period of length $p_{j}$ located on some machine. To fill a (set of) type-$j$ space(s) across the machines, type-$j$ spaces are considered in time, that is, in order of increasing left endpoints. For any given type-$j$ space, a type-$j$ job $J$ with minimum $q_{J}$ among the unscheduled jobs is started at the left endpoint. If the job is short, we continue considering the same space and iterate. Once a job turns out long, the space is filled. We then move on to the next type-$j$ space. This continues either until all type-$j$ spaces are filled, or until there are no more type-$j$ jobs.*

We note that in all stochastic schedules described in this paper, we always ensure that strictly more type-$j$ spaces are created than there are long type-$j$ jobs. In turn, filling always runs out of jobs before all the respective spaces are filled.

#### Scheduling Bernoulli jobs optimally by dynamic programming.

Given Lemma 2.1, it is helpful to recall that an optimal scheduling policy has a representation as a possibly gigantic yet finite decision tree, with as nodes the exponentially many possible states together with the policies’ scheduling decision to schedule the next job $J$ on some idle machine, and as outgoing edges of such a node the two possible realizations of job $J$’s processing time, leading to two different states with corresponding probabilities $q_{J}$ and $(1-q_{J})$, respectively. Any root-leave path of this tree has length $N$, and corresponds to an order in which the $N$ jobs have been started. This is more or less folklore; see also [[5](#ref-5)] for the same discussion[^1]. That means that one can compute an optimal (non-idling) scheduling policy by dynamic programming, albeit clearly not efficiently. As our approach to obtain a PTAS is a refinement of this idea, it helps to understand how this can be done.

[^1]: In the context scheduling normally distributed jobs, also [[21](#ref-21)] exhibits certain dynamic programming algorithms, yet for the objective to maximize the probability of having a bounded makespan, and different from what we do here.

To that end, denote by $\mathbf{m}$ an $m$-dimensional vector of machine loads with the interpretation that $m_{i}$ equals the sum of the non-zero-job sizes $p_{J}$ that have been scheduled on machine $i$. Then, given $\mathbf{m}$, time $t^{*}:=t^{*}(\mathbf{m}):=\min_{\ell}m_{\ell}$ is the earliest point in time when a machine is idle for processing the next job. Let ${\boldsymbol{\nu}}\subseteq\{1,\dots,N\}$ be a variable to denote the set of yet unscheduled jobs[^2]. Denote by $\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})$ the minimal expected sum of completion times for scheduling unscheduled job set ${\boldsymbol{\nu}}$, given the current machine loads $\mathbf{m}$. Note that by independence across jobs, the vector of machine loads $\mathbf{m}$ suffices to describe the snapshot of the schedule that is relevant for future decisions, and together with the leftover jobs ${\boldsymbol{\nu}}$ we have all relevant information to make a scheduling decision at time $t^{*}$. Also note that, due to the policy being non-idling, it is implicit that the first job, say job $J\in{\boldsymbol{\nu}}$, is to be scheduled at time $t^{*}$ on a machine $i^{*}\in\argmin_{\ell}m_{\ell}$. At time $t^{*}$ the policy could start any job $J\in{\boldsymbol{\nu}}$. This results in two possible states: With probability $q_{J}$ the processing time of job $J$ equals $X_{J}=p_{J}$, resulting in state $(\mathbf{m}^{J},{\boldsymbol{\nu}}\setminus J)$, with $\mathbf{m}^{J}$ as new vector of machine loads, so $m^{J}_{i^{*}}=m_{i^{*}}+p_{J}$ and $m^{J}_{i}=m_{i}$ for all machines $i\neq i^{*}$. With probability $(1-q_{J})$ the processing time of job $J$ equals $X_{J}=0$, resulting in state $(\mathbf{m},{\boldsymbol{\nu}}\setminus J)$. Therefore the minimal expected sum of completion times for scheduling unscheduled job set ${\boldsymbol{\nu}}$, given the current machine loads $\mathbf{m}$, are

[^2]: One may wonder about the choice of notation here; this is purely to be in line with the later parts of the paper, where ${\boldsymbol{\nu}}$ denotes the vector of the numbers of leftover jobs per type.

$$
\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})=\min_{J\in{\boldsymbol{\nu}}}\left[q_{J}\biggl(\textup{cost}(\mathbf{m}^{J},{\boldsymbol{\nu}}\setminus J)+(t^{*}+p_{J})\biggr)+(1-q_{J})\biggl(\textup{cost}(\mathbf{m},{\boldsymbol{\nu}}\setminus J)+t^{*}\biggr)\right]\,. \tag{1}
$$

Clearly, the set of all possible machine profiles $\mathbf{m}$ may be exponential, yet it is finite. To compute the (expected cost of an) optimal scheduling policy, we need to compute $\textup{cost}(\mathbf{0},\{1,\dots,N\})$, which we can do via (1) as follows. For a given set of remaining jobs ${\boldsymbol{\nu}}$, let us denote by $\mathbf{m}({\boldsymbol{\nu}})$ the set of the finitely many machine load profiles for the jobs $\{1,\dots,N\}\setminus{\boldsymbol{\nu}}$ that are already scheduled. Because jobs follow Bernoulli distributions, $\mathbf{m}({\boldsymbol{\nu}})$ can be any $m$-partition of any subset of the sizes $\{p_{J}\ |\ J\in\{1,\dots,N\}\setminus{\boldsymbol{\nu}}\}$. As a sanity check, note $\mathbf{m}(\{1,\dots,N\})=\{\mathbf{0}\}$. The base case is given as $\textup{cost}(\mathbf{m},\emptyset)=0$ for all $\mathbf{m}\in\mathbf{m}(\emptyset)$. We compute $\textup{cost}(\mathbf{0},\{1,\dots,N\})$ by computing $\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})$ for all $\mathbf{m}\in\mathbf{m}({\boldsymbol{\nu}})$ via (1), for all ${\boldsymbol{\nu}}$ in order $|{\boldsymbol{\nu}}|=0$, $|{\boldsymbol{\nu}}|=1$, …, $|{\boldsymbol{\nu}}|=N$. Note that this can be exponential in $N$, yet it is finite. A rough estimate gives a computation time of $\textup{O}(\,N2^{N^{2}+N}\,)$, since there are $\textup{O}(\,2^{N}\,)$ many sets of unscheduled jobs ${\boldsymbol{\nu}}$, $\textup{O}(\,(2^{N})^{m}\,)$ $\subseteq$ $\textup{O}(\,2^{N^{2}}\,)$ many load profiles $\mathbf{m}\in\mathbf{m}({\boldsymbol{\nu}})$, and the recursion itself has depth $\textup{O}(\,N\,)$. The policy itself is defined by the mapping of the states $(\mathbf{m},{\boldsymbol{\nu}})$ to the decision to start job $J$ as a minimizer in (1). We summarize.

###### Theorem 2.4.

*The above dynamic program yields an optimal non-anticipatory scheduling policy for scheduling Bernoulli jobs.*

Note that other, maybe simpler dynamic programming formulations are also possible, yet the above presentation lends itself for the necessary adjustments later in the paper when we assume a bounded number of job types; see Section 6. Also note that the computation time is polynomial for a constant number of jobs. Using Lemma 2.2, one can also argue that the computation time of the above dynamic program is polynomial if there is only a constant number of job types and a constant number of machines. However the sole assumption of a constant number of job types does not suffice to get an efficient algorithm.

## 3 Basic Ideas and Structural Theorem for Two Job Types

To introduce the main ideas behind the structural theorem and not cover them up with excessive notation, we here consider the special case where the input consists of only two types of jobs with size parameters $p_{1}>p_{2}$.

#### Overview.

The basic idea is to ensure that jobs of type $p_{i}$ are only started at multiples of $\varepsilon p_{i}$ so that the number of different load profiles per job type is bounded by $\textup{O}(\,m^{1/\varepsilon}\,)$, which leads to a polynomial bound on the state space in the dynamic program. However, there are a few observations and caveats in dealing with this, discussed next.

A first assumption that we make is that the two size parameters $p_{1},p_{2}$ are sufficiently separated, parametrized by $\varepsilon$, that is,

$$
p_{2}\leq\varepsilon^{2}p_{1}\,.
$$

If this assumption is not true, it means that the two size parameters have a constant ratio. This case is much simpler, essentially because, when restricting to start times that are multiples of $\varepsilon p_{2}$ for *both* types of jobs, we only lose a $1+\mbox{\(\textup{O}(\,\varepsilon\,)\)}$ factor in the objective function and obtain a polynomial number of possible machine load profiles to keep track of in the dynamic program. An additional assumption that is w.l.o.g. and will be helpful is that $1/\varepsilon$ is an integer.

Now, the main issue that has to be resolved is the following. Assume that we would simply alter the given optimal scheduling policy $\Pi$ by “aligning” all jobs to be started only at their eligible time points $\varepsilon p_{1}$ and $\varepsilon p_{2}$, respectively. Then we either violate the relative order of start times and hence the resulting policy would no longer be guaranteed to be non-anticipatory, because the decision to start jobs could depend on realizations of jobs that have been started earlier. Or, in the attempt to fix this issue by just enforcing this relative order, we would have to potentially introduce too large delays for the jobs with smaller size $p_{2}$, because $\varepsilon p_{1}\gg p_{2}$. The solution is to depart from the way $\Pi$ schedules the small sized jobs by introducing idle periods on the machines in which we greedily schedule “enough of them”, so that -in a nutshell- at any later point in time our new policy has no information deficit in comparison to the original, optimal policy $\Pi$, and therefore we can still simulate its scheduling decisions of long jobs. Based on an optimal scheduling policy $\Pi$, this process is done in four phases, which we sketch next.

In Phase 1, we generate a certain idle interval on each machine, while maintaining a bounded total expected cost. In Phase 2, these idle intervals are partially filled with greedy processing of small jobs (type-2) in order of their index, and all other processing of type-2 jobs is done on the basis of greedy filling of the type-2 spaces with type-2 jobs, according to Definition 2.3. As a result, the (stochastic) schedule has the property that it will always be “ahead” in the processing of type-2 volume, when compared to the original (stochastic) schedule. Then we slightly stretch the $\varepsilon p_{1}$ time grid in Phase 3, to avoid long type-2 jobs “crossing” the $\varepsilon p_{1}$ time points, and to generate some more idle intervals to accommodate the final phase. In the final Phase 4, we reorder the scheduling of type-1 and type-2 jobs within all intervals of the (stretched) $\varepsilon p_{1}$ time grid, to make sure that the type-1 jobs, if any, start at the beginning of that interval, and the type-2 jobs are scheduled in an interval after that. The resulting delay of type-2 jobs is affordable because of being ahead with processing of type-2 volume. Arguing that the resulting policy is still non-anticipatory is key, and crucially uses the property of always being ahead in terms of processing type-2 volume. That type-2 jobs are scheduled at eligible time points will follow from scheduling them greedily.

#### Details.

Let $\Pi$ be an optimal non-anticipatory policy. By Lemma 2.1, it is non-idling, and by Lemma 2.2, if it starts a job $J$ of type $j$, then $J$ has the smallest index of all remaining jobs of type $j$. As a matter of fact, the last property will remain to hold throughout. We construct a “stratified” policy $\Pi^{\prime}$ (defined next) from $\Pi$ in four phases, so that $\Pi^{\prime}$ does not have a much higher total expected cost than $\Pi$.

###### Definition 3.1 (Stratified policy for two types).

*Given time points $Q_{2}\supseteq Q_{1}\ni 0$ and *threshold time points* $p_{1}^{\circ}\in Q_{1},p_{2}^{\circ}\in Q_{2}$, we say policy $\Pi$ is *stratified with respect to $(Q_{1},Q_{2})$ and $(p^{\circ}_{1},p_{2}^{\circ})$* if it satisfies the following two properties for all times $t$.*

- (i) *If* $\Pi$ *starts a job* $J$ *of type* $j$ *at time* $t$*, then* $t\in Q_{j}$*.*
- (ii) *If* $\Pi$ *starts a job* $J$ *of type* $j$ *and* $J$ *is long, then* $\Pi$ *starts no job on the same machine between* $c_{J}$*, the completion time of* $J$*, and* $t^{\prime}:=\min\{t\in Q_{j}\mid t\geq\max\{p_{j}^{\circ},c_{J}\}\}$*, the next time point from* $Q_{j}$ *not before* $p_{j}^{\circ}$*.*
- (iii) $\Pi$ *starts jobs of the same type in order of index.*

For two job types we will use $p_{j}^{\circ}=p_{j}$, but in the next section with more than two types we will need to adapt the choice of the $p^{\circ}_{j}$’s. For simplicity we therefore omit the superscript <sup>∘</sup> in this section. The time points $Q_{1},Q_{2}$ will be defined at the end of the following sequence of four transformations. In each of the four phases that follow, we define a certain stochastic schedule. For the first and last, we will also argue that there exists a policy that computes this stochastic schedule. The first stochastic schedule is $\mbox{\({\mathcal{S}}\)}=\mbox{\({\mathcal{S}}\)}(\Pi)$.

### 3.1 Phase $1$: Generating idle time

In this phase, we insert idle intervals that will be filled with a number of type-2 jobs in the subsequent phase. To formally describe this phase, consider any job $J$ of type $j$.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$:** For $J$, let $S_{J}^{1}=S_{J}$ if $S_{J}<p_{1}$, and $S_{J}^{1}=S_{J}+3(1+\varepsilon)\varepsilon p_{1}$ otherwise. Every job is started on the same machine as in ${\mathcal{S}}$.

*[Inline SVG figure not rendered]*

**Figure 1:** A specific machine under schedules ${\mathcal{S}}$ and $\mbox{\({\mathcal{S}}\)}^{1}$ respectively. Blue jobs have length $p_{1}$, red jobs have length $p_{2}$, and the little circles denote zero length jobs. Note that the order of circles does not matter because we are depicting a schedule, not a policy. In our figures, $\varepsilon=1/8$, and $p_{2}=p_{1}/80$.

For a particular machine, $\mbox{\({\mathcal{S}}\)}^{1}$ is shown in Figure 1. Note that $\mbox{\({\mathcal{S}}\)}^{1}$ has an idle-time interval on every machine $i$, from the first completion time at or after time $p_{1}$ on that machine, called $C_{i}^{+}$ in the following, until time $S_{i}^{+}:=C_{i}^{+}+3(1+\varepsilon)\varepsilon p_{1}$. If on some machine $i$ no job ends after time $p_{1}$, there is no reserved idle interval necessary, and one may think of $C_{i}^{+}=\infty$. The following lemma is straightforward.

###### Lemma 3.2.

*Stochastic schedule $S^{1}$ is feasible, there exists a policy $\Pi^{1}$ such that $S(\Pi^{1})=S^{1}$, and for every job $J$, $S_{J}^{1}\leq(1+\varepsilon_{1})S_{J}$ where $\varepsilon_{1}\in\mbox{\(\textup{O}(\,\varepsilon\,)\)}$.*

### 3.2 Phase $2$: (Partially) filling the idle time

In this phase, we transform $\mbox{\({\mathcal{S}}\)}^{1}$ into $\mbox{\({\mathcal{S}}\)}^{2}$ by partially filling the newly created idle intervals $[C_{i}^{+},S_{i}^{+})$ with jobs of type $2$ of a specific total volume. This results in a policy that, after some specific time point, has an information surplus regarding the realizations of such jobs, which in turn will allow us to “rearrange” some jobs later.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$:** For each machine $i$, copy $\mbox{\({\mathcal{S}}\)}^{1}$ up to time $C_{i}^{+}$. If $C_{i}^{+}<\infty$, reserve $(\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor+1)$ consecutive *type $2$-spaces* in the interval $[C_{i}^{+}+(1+\varepsilon)\varepsilon p_{1},C_{i}^{+}+(1+\varepsilon)\varepsilon p_{1}+(\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor+1)p_{2})$ on machine $i$. Now suppose $\Pi^{1}$ starts job $J$ on machine $i$ at time $t\geq S_{i}^{+}$. There are three cases: • If $J$ is of type $1$, then in $\mbox{\({\mathcal{S}}\)}^{2}$, job $J$ is also started on machine $i$ at time $t$. • If $J$ is of type $2$ and long, then in $\mbox{\({\mathcal{S}}\)}^{2}$, reserve a type-$2$ space $[t,t+p_{2})$ on machine $i$. • If $J$ is of type $2$ and short, then we ignore it (for now). The stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is then obtained by filling the type-$2$ spaces with the unscheduled type-$2$ jobs according to Definition 2.3, plus one additional dummy job of type $2$ that is always long. This dummy job is the last job to be filled and its completion time does not contribute to the objective function.

*[Inline SVG figure not rendered]*

**Figure 2:** A specific machine with respect to $\mbox{\({\mathcal{S}}\)}^{1}$ and $\mbox{\({\mathcal{S}}\)}^{2}$. Note the filling of type 2-spaces.

See Figure 2 for a depiction of $\mbox{\({\mathcal{S}}\)}^{2}$ on a specific machine.

We introduce the dummy job to ensure that one additional space is reserved for zero-length type-$2$ jobs that are not followed by a long type-$2$ job, to make sure that they can be started in this and subsequent phases. Note that, due to the filling of type-2 jobs in the idle interval that has been created in Phase 1, all type-2 jobs have been relocated to be processed earlier, so that there is at least one empty space. Thus, this additional dummy job does not delay any other jobs.

Next, we note some straightforward properties of $\mbox{\({\mathcal{S}}\)}^{2}$.

###### Lemma 3.3.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is feasible.*

In this phase and the next one, we do not specifically argue that there is a (non-anticipatory) policy that computes $\mbox{\({\mathcal{S}}\)}^{2}$, or that the cost of $\mbox{\({\mathcal{S}}\)}^{2}$ is reasonably bounded, even though these statements hold. We later argue that analogous statements hold after Phase $4$. To this end, we prove another lemma, for which we let $V_{2}(t,i,\mbox{\({\mathcal{S}}\)})$ be the (stochastic) total type-$2$ volume processed up to time $t$ on machine $i$ by schedule ${\mathcal{S}}$.

###### Lemma 3.4.

*Consider any machine $i$. The following hold:*

- (i) *For any time* $t\geq 0$*, the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{2}$ *has started on machine* $i$ *by time* $t$ *is equal to the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started on machine* $i$ *by time* $t$*.*
- (ii) *For any* $t\geq S_{i}^{+}$*: if* $\mbox{\({\mathcal{S}}\)}^{2}$ *has not started all type-*$2$ *jobs by* $t$*, then* $V_{2}(t,i,\mbox{\({\mathcal{S}}\)}^{2})>V_{2}(t,i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{1}$*.*
- (iii) *Machine* $i$ *is idle throughout* $[C_{i}^{+},C_{i}^{+}+(1+\varepsilon)\varepsilon p_{1})$ *and* $[C^{+}_{i}+2(1+\varepsilon)\varepsilon p_{1},S_{i}^{+})$*.*

###### Lemma 3.5.

*The total volume of type-$2$ jobs started on a machine $i$ under $\mbox{\({\mathcal{S}}\)}^{2}$ in an interval $I_{k}$ for $k\geq 1$ is strictly less than $(1+\varepsilon)\varepsilon p_{1}$ and, if $\mbox{\({\mathcal{S}}\)}^{2}$ starts a long type-1 job on $i$ within $I_{k}$, then it is strictly less than $\varepsilon p_{1}$.*

### 3.3 Phase $3$: Extending intervals

To define the next phase, we first partition $[0,\infty)$ into intervals. More specifically, let $l_{0}:=0$, and $l_{k+1}:=p_{1}+k\varepsilon p_{1}$, for all $k\in\mathbb{N}_{\geq 0}$. Further, we let $I_{k}=[l_{k},l_{k+1})$, $k\geq 0$, be the corresponding time intervals in between.

Observe that in $\mbox{\({\mathcal{S}}\)}^{2}$ it is possible that a single type-$2$ job is processed in two consecutive intervals. As preparation for the next phase, we would like to avoid this. In addition, and in anticipation of satisfying $(ii)$ in Definition 3.1, we would like to ensure that, after the completion time of any long type-$1$ job on machine $i$, there is sufficient time where no job starts on machine $i$. For these reasons, we generously extend intervals by a $(1+5\varepsilon)$ factor. Formally, for $I_{k}=[l_{k},l_{k+1})$ with $k\geq 0$, let $I_{k}^{\prime}:=[l_{k}^{\prime},l_{k+1}^{\prime})$ with $l_{k}^{\prime}:=(1+5\varepsilon)l_{k}$.

To keep track of how time points in different schedules correspond, for any two phases[^3] $i,j\in\{1,2,3\}$ we define the function $f^{i\to j}:\mathbb{R}_{\geq 0}\to\mathbb{R}_{\geq 0}$ to map any time in $\mbox{\({\mathcal{S}}\)}^{i}$ to a corresponding time in schedule $\mbox{\({\mathcal{S}}\)}^{j}$. So for $i,j\in\{1,2,3\}$ and some time $t$, the function $f^{i\to j}$ keeps the distance from the left endpoint of the ambient interval fixed, where we use $I_{0},I_{1},\dots$ for $\mbox{\({\mathcal{S}}\)}^{1},\mbox{\({\mathcal{S}}\)}^{2}$ and $I_{0}^{\prime},I_{1}^{\prime},\dots$ for $\mbox{\({\mathcal{S}}\)}^{3}$. It is sufficient to give a formal definition for consecutive phases; the other functions can be obtained by composition:

[^3]: Our functions do not refer to the original schedule because the transformation is machine-dependent between ${\mathcal{S}}$ and $\mbox{\({\mathcal{S}}\)}^{1}$.

$$
\begin{align*}
f^{1\to 2} & =f^{2\to 1}\text{ is the identity,} \\
f^{2\to 3}(t) & =l^{\prime}_{k}+(t-l_{k})\text{ where \(k=\max\{k^{\prime}\mid l_{k^{\prime}}\leq t\}\),} \\
f^{3\to 2}(t) & =\inf\{t^{\prime}\mid f^{2\to 3}(t^{\prime})\geq t\}=\min\{l_{k}+(t-l^{\prime}_{k}),l_{k+1}\}\text{ where \(k=\max\{k^{\prime}\mid l^{\prime}_{k^{\prime}}\leq t\}\).}
\end{align*}
$$

Clearly, all of these functions are non-decreasing.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{3}$:** Every job started in $\mbox{\({\mathcal{S}}\)}^{2}$ at time $t$ is started in $\mbox{\({\mathcal{S}}\)}^{3}$ at time $f^{2\to 3}(t)$ on the same machine.

*[Inline SVG figure not rendered]*

**Figure 3:** Schedule $\mbox{\({\mathcal{S}}\)}^{3}$. Note how the interval size has increased and how each job starts at the same distance from the left endpoints in the corresponding intervals under $\mbox{\({\mathcal{S}}\)}^{2}$ and $\mbox{\({\mathcal{S}}\)}^{3}$.

Figure 3 depicts $\mbox{\({\mathcal{S}}\)}^{3}$.

We argue that schedule $\mbox{\({\mathcal{S}}\)}^{3}$ is feasible, that type-$2$ jobs get processed completely within a single interval, and that after the completion time of each long type-$1$ job there is a period of idleness on that machine. Furthermore, we give an adapted version of Lemma 3.4.

###### Lemma 3.6.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{3}$ is feasible.*

###### Lemma 3.7.

*Consider any long type-$1$ job $J$ with $S_{J}^{3}\notin I_{0}^{\prime}$. Let $i$ be the machine on which $J$ is scheduled in $\mbox{\({\mathcal{S}}\)}^{3}$, and let $k,\ell$ be so that $C^{2}_{J}\in I_{k}$ and $C^{3}_{J}\in I_{\ell}^{\prime}$. Then $\ell<k-1$, and in $\mbox{\({\mathcal{S}}\)}^{3}$ machine $i$ is idle during the interval $[C^{3}_{J},f^{2\to 3}(C^{2}_{J}))$. This implies that interval $I^{\prime}_{\ell+1}$ is idle.*

###### Lemma 3.8.

*Consider any machine $i$. The following hold:*

- (i) *For any time* $t\geq 0$*, the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{3}$ *has started on machine* $i$ *by time* $t$ *is equal to the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started on machine* $i$ *by time* $f^{3\to 1}(t)$*.*
- (ii) *For any* $t\geq f^{1\to 3}(S_{i}^{+})$*: if* $\mbox{\({\mathcal{S}}\)}^{3}$ *has not started all type-*$2$ *jobs by* $t$*, then*

  $$
  V_{2}(t,i,\mbox{\({\mathcal{S}}\)}^{3})>V_{2}(f^{3\rightarrow 1}(t),i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{1}\,.
  $$
- (iii) *Let* $k,\ell$ *be so that* $C_{i}^{+}\in I_{k}$ *and* $S_{i}^{+}\in I_{\ell}$*. Note that by construction* $\ell\geq k+3$*. Then* $\mbox{\({\mathcal{S}}\)}^{3}$ *does not start any jobs on machine* $i$ *in* $I_{k}^{\prime}$ *or* $I_{\ell-1}^{\prime}$*.*

The following lemma follows directly from Lemma 3.5 and the fact that any job is started in the same interval and machine under $\mbox{\({\mathcal{S}}\)}^{3}$ as it was under $\mbox{\({\mathcal{S}}\)}^{2}$.

###### Lemma 3.9.

*The volume of type-2 jobs started on machine $i$ within an interval $I_{k}^{\prime}$ with $k^{\prime}\geq 1$ under $\mbox{\({\mathcal{S}}\)}^{3}$ is strictly less than $(1+\varepsilon)\varepsilon p_{1}$, and, if a long type-1 job starts on $i$ within $I_{k}^{\prime}$, then it is even strictly less than $\varepsilon p_{j}$.*

### 3.4 Phase $4$: Reordering jobs

Define $f^{3\to 4}=f^{4\to 3}$ as the identity. To obtain $\mbox{\({\mathcal{S}}\)}^{4}$ from $\mbox{\({\mathcal{S}}\)}^{3}$, we reorder jobs so that every type-$1$ job $J$ with $S^{3}_{J}\in I^{\prime}_{k}$, $k\geq 1$, is started at the left endpoint of $I^{\prime}_{k}$, i.e., $S^{4}_{J}=l_{k}^{\prime}$, and type-2 jobs, if any, follow it.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$:** Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$ starts jobs in the same way as $\mbox{\({\mathcal{S}}\)}^{3}$ in $I_{0}^{\prime}$. Consider any other interval $I^{\prime}_{k}$ with $k\geq 1$. For all machines $i$, let $\mathcal{J}_{k}^{1}(i)$ and $\mathcal{J}_{k}^{2}(i)$ be the sets of jobs of type $1$ and $2$, respectively, that are started on machine $i$ under $\mbox{\({\mathcal{S}}\)}^{3}$ with $S^{3}_{J}\in I_{k}^{\prime}$. Then $\mbox{\({\mathcal{S}}\)}^{4}$ starts all jobs of $\mathcal{J}_{k}^{1}(i)$ on machine $i$ at $l_{k}^{\prime}$, the left endpoint of $I_{k}^{\prime}$. Let $n(\mathcal{J}_{k}^{2}(i))$ be the number of long type-$2$ jobs contained in $\mathcal{J}_{k}^{2}(i)$. There are two cases for handling $\mathcal{J}_{k}^{2}(i)$: (i) If $\mathcal{J}_{k}^{1}(i)$ contains no long job, then, in $\mbox{\({\mathcal{S}}\)}^{4}$, we create $n(\mathcal{J}_{k}^{2}(i))$ type-$2$-spaces on machine $i$ as early as possible in the interval $I_{k}^{\prime}$, namely during $[l_{k}^{\prime},l_{k}^{\prime}+n(\mathcal{J}_{k}^{2}(i))p_{2})$. (ii) Otherwise, let $J^{*}$ be the (only) long type-1 job in $\mathcal{J}^{1}_{k}(i)$. Note that this is the last job that $\mbox{\({\mathcal{S}}\)}^{3}$ starts in $I^{\prime}_{k}$ on machine $i$. Let $\ell$ be such that $C_{J^{*}}^{4}\in I_{\ell}^{\prime}$. In $\mbox{\({\mathcal{S}}\)}^{4}$, we create $n(\mathcal{J}_{k}^{2}(i))$ type-$2$-spaces on machine $i$ as early as possible in the interval *after* $I_{\ell}^{\prime}$, namely during $[l_{\ell+1}^{\prime},l_{\ell+1}^{\prime}+n(\mathcal{J}_{k}^{2}(i))p_{2})$. Finally, $\mbox{\({\mathcal{S}}\)}^{4}$ is obtained by filling the type-2 spaces, as per Definition 2.3.

*[Inline SVG figure not rendered]*

**Figure 4:** Schedule $\mbox{\({\mathcal{S}}\)}^{4}$. The first block of type-2 jobs corresponds to spaces created due to type-2 jobs scheduled earlier under $\mbox{\({\mathcal{S}}\)}^{3}$. The second block of type-2 jobs is moved as early as possible in the interval. (Note that job identities may change, because that happens simultaneously on all machines.) Also note that the relative order of type-1 jobs remains the same, and that such jobs only start on left-endpoints of intervals.

The reservation of type-2 spaces *after* interval $I_{\ell}^{\prime}$ is done to fulfill (ii) of Definition 3.1, which again is important for the dynamic program in Section 6. See Figure 4 for a depiction of schedule $\mbox{\({\mathcal{S}}\)}^{4}$.

###### Lemma 3.10.

*In $\mbox{\({\mathcal{S}}\)}^{4}$, the execution of any type-2 job is completely in an interval $I_{k}^{\prime}$.*

We come to the crucial part of the analysis of Phase 4. For any machine $i$, we define a number of time points: Let $x_{i,k}$ be the start time of the $k$-th long type-$1$ job, say $J$, that is started in $\mbox{\({\mathcal{S}}\)}^{4}$ on machine $i$ at a time $t\geq f^{1\to 4}(S_{i}^{+})$. Further, let $\ell$ be such that $C_{J}^{4}\in I_{\ell}^{\prime}$, and define $y_{i,k}$ to be $l_{\ell+2}^{\prime}$. (If no such job exists, $x_{i,k}=y_{i,k}=\infty$.) Note that Lemma 3.7 implies $x_{i,k+1}\geq y_{i,k}$. Also note that Lemma 3.7, Lemma 3.9, and the construction of $\mbox{\({\mathcal{S}}\)}^{4}$ imply the following.

###### Fact 3.11.

*For any machine $i$ and $k\geq 1$, it holds that*

$$
V_{2}(y_{i,k},i,\mbox{\({\mathcal{S}}\)}^{4})-V_{2}(x_{i,k},i,\mbox{\({\mathcal{S}}\)}^{4})<\varepsilon p_{1}\,.
$$

We have the following crucial lemma on processing type-1 jobs and on processing type-2 volume.

###### Lemma 3.12.

*Consider any machine $i$. The following hold.*

- (i) *For any time* $t\geq 0$*, the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{4}$ *has started on machine* $i$ *by time* $t$ *is at least the number of type-*$1$ *jobs that* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started on machine* $i$ *by time* $f^{4\to 1}(t)$*.*
- (ii) *For any* $t\geq f^{1\to 4}(S_{i}^{+})$ *with* $t\notin(x_{i,k},y_{i,k})$ *for all* $k\geq 1$ *and* $t=l_{\ell}^{\prime}$ *(for some* $\ell\geq 1$*), if* $\mbox{\({\mathcal{S}}\)}^{4}$ *has not started all type-*$2$ *jobs by time* $t$*, then*

  $$
  V_{2}(t,i,\mbox{\({\mathcal{S}}\)}^{4})>V_{2}(f^{4\to 1}(t),i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{1}\,.
  $$

###### Proof.

We focus on a fixed machine $i$. Part (i) directly follows using that no type-1 job is started later in $\mbox{\({\mathcal{S}}\)}^{4}$ than in $\mbox{\({\mathcal{S}}\)}^{3}$ and Lemma 3.8 (i).

Note that by Lemma 3.8 (ii) it suffices to show that for any $t$ with $t\notin(x_{i,k},y_{i,k})$, for all $k\geq 1$ and $t=l_{\ell}^{\prime}$ (for some $\ell\geq 0$), if $\mbox{\({\mathcal{S}}\)}^{4}$ has not started all type-$2$ jobs by time $t$, then

$$
V_{2}(t,i,\mbox{\({\mathcal{S}}\)}^{4})=V_{2}(f^{4\to 3}(t),i,\mbox{\({\mathcal{S}}\)}^{3})\,.
$$

We show this statement by induction on $k$. Recall that $f^{4\to 3}(t)=t$. Schedules $\mbox{\({\mathcal{S}}\)}^{3}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ process volume of the same type at every $t\in[0,x_{i,1}]$ on machine $i$ and therefore we have $V_{2}(l_{\ell}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})=V_{2}(l_{\ell}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{3})$ for any left endpoint $l_{\ell}^{\prime}\in[0,x_{i,1})$, as well as $V_{2}(x_{i,1},i,\mbox{\({\mathcal{S}}\)}^{4})=V_{2}(x_{i,1},i,\mbox{\({\mathcal{S}}\)}^{3})$, which completes the base case. Now, assume that the statement holds up to some $x_{i,k}$. We first claim that it then also holds for $y_{i,k}$. This holds because by (ii) in the construction of $\mbox{\({\mathcal{S}}\)}^{4}$, (if not all type-$2$ volume has been processed by $y_{i,k}$,) the type-$2$ volume processed in interval $[x_{i,k},y_{i,k}]$ is the same in both $\mbox{\({\mathcal{S}}\)}^{3}$ and $\mbox{\({\mathcal{S}}\)}^{4}$. To conclude the inductive step, note that the statement extends to all $t\in[y_{i,k},x_{i,k+1}]$ with $t=l_{\ell}^{\prime}$ (for some $\ell\geq 1$) because by (i) in the construction of $\mbox{\({\mathcal{S}}\)}^{4}$, $\mbox{\({\mathcal{S}}\)}^{3}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ process the same amount of type-$2$ volume in each interval $[l_{\ell}^{\prime},l_{\ell+1}^{\prime}]\subseteq[y_{i,k},x_{i,k+1}]$. ∎

This lemma allows us to show the following central lemma about Phase 4.

###### Lemma 3.13.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$ is feasible, there exists a non-anticipatory policy $\Pi^{4}$ such that $S(\Pi^{4})=\mbox{\({\mathcal{S}}\)}^{4}$, and $S_{J}^{4}\leq(1+5\varepsilon)S_{J}^{1}$ for each job $J$.*

###### Proof.

We first argue the feasibility of $\mbox{\({\mathcal{S}}\)}^{4}$. By Lemma 3.6, it suffices to realize that the “reordering” of Phase 4 does no harm to the feasibility. In that respect, the critical step defining $\mbox{\({\mathcal{S}}\)}^{4}$ is starting the type-1 jobs at the left endpoints $l^{\prime}_{k}$ of intervals $I^{\prime}_{k}$ in which $\mbox{\({\mathcal{S}}\)}^{3}$ starts them. This means these jobs are potentially scheduled *earlier* in $\mbox{\({\mathcal{S}}\)}^{4}$ than in $\mbox{\({\mathcal{S}}\)}^{3}$. However, Lemma 3.7 guarantees that this cannot create any overlap with earlier processing of type-1 jobs. Moreover, we claim that the subsequent filling of type-2 jobs is feasible, too. Here, it is important to realize that *after* completing a type-1 job in $\mbox{\({\mathcal{S}}\)}^{4}$ in interval $I^{\prime}_{\ell}$, Lemma 3.7 shows that the interval $I^{\prime}_{\ell+1}$ is idle (under $\mbox{\({\mathcal{S}}\)}^{3}$). That idle interval is sufficient to accommodate the required volume $n(\mathcal{J}_{k}^{2}(i))p_{2}$ of type-2 space (in $\mbox{\({\mathcal{S}}\)}^{4}$). The other reservations of type-$2$ spaces in (i) are fully contained in an otherwise free interval (Lemma 3.9). Thus, this shows that the filling of type-$2$ jobs is feasible, too.

We next show that a non-anticipatory policy $\Pi^{4}$ exists such that $\mbox{\({\mathcal{S}}\)}(\Pi^{4})=\mbox{\({\mathcal{S}}\)}^{4}$. First, recall that we have only established an analogous statement for Phase 1 (in Lemma 3.2) and not for Phases 2 and 3. Also recall that $\mbox{\({\mathcal{S}}\)}^{1}$, $\mbox{\({\mathcal{S}}\)}^{2}$, $\mbox{\({\mathcal{S}}\)}^{3}$, and $\mbox{\({\mathcal{S}}\)}^{4}$ all start jobs identically during interval $I_{0}$, so $\Pi^{4}$ can simply replicate $\Pi^{1}$ during that interval. Further, during $I_{0}^{\prime}\setminus I_{0}$, $\mbox{\({\mathcal{S}}\)}^{4}$ does not start any jobs.

Now, consider any interval $I_{k}^{\prime}$ with $k\geq 1$. We first show that at the start of the interval, $\Pi^{4}$ has enough information to start all jobs that $\mbox{\({\mathcal{S}}\)}^{4}$ starts at time $l_{k}^{\prime}$. To that end, we distinguish the machines based on two different cases, machines $i$ for which $I_{k}^{\prime}\subseteq[f^{1\to 4}(C^{+}_{i}),f^{1\to 4}(S_{i}^{+}))$, and those for which $l_{k+1}^{\prime}>f^{1\to 4}(S^{+}_{i})$. Note that by Lemma 3.4 (iii) if $l_{k}^{\prime}<f^{1\to 4}(C^{+}_{i})$, no jobs start in $I_{k}^{\prime}$, since $k\neq 0$.

On machine $i$ such that $I_{k}^{\prime}\subseteq[f^{1\to 4}(C^{+}_{i}),f^{1\to 4}(S_{i}^{+}))$, interval $I_{k}^{\prime}$ only contains start times of type-$2$ spaces, which were defined in Phase $2$, in $\mbox{\({\mathcal{S}}\)}^{4}$. These start times depend only on the completion time $C_{i}^{+}$ of the first job completed after $p_{1}$ in $\mbox{\({\mathcal{S}}\)}^{1}$. This in turn only depends on the processing times of the jobs started within $I_{0}^{\prime}$, so $\Pi^{4}$ actually has all information necessary to determine all start times of type-$2$ spaces on machine $i$ in $I_{k}^{\prime}$. In particular it has sufficient information to start all jobs at time $l_{k}^{\prime}$.

For machine $i$ such that $l_{k+1}^{\prime}>f^{1\to 4}(S^{+}_{i})$, first note that, by Lemma 3.4 (iii), no type-$2$ spaces are reserved by $\Pi^{4}$ within the interval $I_{k}^{\prime}\cap[f^{1\to 4}(C^{+}_{i}),f^{1\to 4}(S_{i}^{+}))$. I.e., in $I_{k}^{\prime}$, policy $\Pi^{4}$ simulates what $\Pi^{1}$ does in $I_{k}$. Specifically, policy $\Pi^{4}$ starts type-$1$ jobs from $I_{k}$ at time $l_{k}^{\prime}$ in the same order as in $\Pi^{1}$ over all such machines. To be able to do this, $\Pi^{4}$ needs to “know” (i.e., have started) the realization of all type-$2$ jobs that $\Pi^{1}$ starts until $l_{k+1}$, and the realization of all type-$1$ jobs that $\Pi^{1}$ starts until $l_{k}$. We make two claims:

- (i) All type-$1$ jobs that start before time $l_{k}$ in $\mbox{\({\mathcal{S}}\)}^{1}$ start before time $l_{k}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$.
- (ii) All type-$2$ jobs that start before time $l_{k+1}$ in $\mbox{\({\mathcal{S}}\)}^{1}$ start before time $l_{k}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$.

Indeed, (i) is implied by Lemma 3.12 (i). To see (ii), note that there are precisely three types of machines to consider:

- Machines $i^{\prime}$ with $l_{k+1}^{\prime}\leq f^{1\to 4}(S_{i^{\prime}}^{+})$. We observe that, since $\mbox{\({\mathcal{S}}\)}^{4}$ and $\mbox{\({\mathcal{S}}\)}^{1}$ are identical during $I_{0}$ and $\mbox{\({\mathcal{S}}\)}^{1}$ does not start any jobs in $[C_{i^{\prime}}^{+},S_{i^{\prime}}^{+})$ on machine $i^{\prime}$, all type-2 jobs started on machine $i^{\prime}$ before time $l_{k+1}$ in $\mbox{\({\mathcal{S}}\)}^{1}$ have been started on machine $i^{\prime}$ before time $l_{k}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$.
- Machines $i^{\prime}$ with $f^{1\to 4}(S_{i^{\prime}}^{+})<l_{k+1}^{\prime}$ and $l_{k}^{\prime}\notin(x_{i^{\prime},z},y_{i^{\prime},z})$ for all $z\geq 1$. Lemma 3.12 (ii) implies that $V_{2}(l_{k}^{\prime},i^{\prime},\mbox{\({\mathcal{S}}\)}^{4})>V_{2}(l_{k}+\varepsilon p_{1},i^{\prime},\mbox{\({\mathcal{S}}\)}^{1})=V_{2}(l_{k+1},i^{\prime},\mbox{\({\mathcal{S}}\)}^{1})$. In words, by Lemma 3.12 (ii), $\mbox{\({\mathcal{S}}\)}^{4}$ is more than $\varepsilon p_{1}$ ahead on type-$2$ volume w.r.t. $\mbox{\({\mathcal{S}}\)}^{1}$, and hence, is still ahead w.r.t. $\mbox{\({\mathcal{S}}\)}^{1}$, at time $\varepsilon p_{1}$ later.
- Machines $i^{\prime}$ with $f^{1\to 4}(S_{i^{\prime}}^{+})<l_{k+1}^{\prime}$ and $l_{k}^{\prime}\in(x_{i^{\prime},z},y_{i^{\prime},z})$ for some $z\geq 1$. Then $l_{k}^{\prime}+\varepsilon p_{1}<y_{i^{\prime},z}$ since $y_{i^{\prime},z}$ is the endpoint of an interval $I_{\ell}^{\prime}$. Hence, Lemma 3.12 (ii) combined with Fact 3.11 implies that $V_{2}(l_{k}^{\prime},i^{\prime},\mbox{\({\mathcal{S}}\)}^{4})>V_{2}(l_{k}+\varepsilon p_{1},i^{\prime},\mbox{\({\mathcal{S}}\)}^{1})=V_{2}(l_{k+1},i^{\prime},\mbox{\({\mathcal{S}}\)}^{1})$.

Thus, policy $\Pi^{4}$ has sufficient information to start jobs at time $l_{k}^{\prime}$. It proceeds as follows. At time $l_{k}^{\prime}$, policy $\Pi^{4}$ starts the type-$1$ jobs in the same order that $\Pi^{1}$ starts them in $I_{k}$. After that, it has started all necessary type-$1$ jobs, and has all information to determine the number of type-$2$ spaces to reserve on each machine in $I_{k}^{\prime}$. These are subsequently filled using type-$2$ filling as described in Definition 2.3.

Finally, regarding the start times, we use the fact that $\mbox{\({\mathcal{S}}\)}^{1}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ are identical within $I_{0}$. Moreover, from (i) and (ii), it is clear that no job is delayed by more than a factor $(1+5\varepsilon)$, which is only caused by the stretching in Phase 3, as $l_{k}^{\prime}=(1+5\varepsilon)l_{k}$. ∎

By construction we also have the following property.

###### Lemma 3.14.

*Consider a long type-1 job $J$ on machine $i$ with $C_{J}^{4}\in I_{k}^{\prime}$. Then $\mbox{\({\mathcal{S}}\)}^{4}$ starts no jobs on $i$ during $I_{k}^{\prime}$, and no type-$1$ job during $I_{k+1}^{\prime}$.*

We are now ready to define the time points $Q_{1},Q_{2}$, which are the time points at which a stratified policy can start jobs of type 1 and 2, respectively. They are later needed to define the dynamic program to solve for an optimal stratified policy. For $Q_{2}$, we allow time points that are a multiple of $\varepsilon p_{2}$ to the right of the left endpoint in an interval $I_{k}^{\prime}$ such that the corresponding type-2 job would still be fully contained in that interval. For $Q_{1}$, we include all of $Q_{2}^{0}$ as well, but only the left endpoint of $I_{k}^{\prime}$ for $k\geq 1$.

###### Definition 3.15.

*Let $Q_{2}:=\bigcup_{k\geq 0}Q_{2}^{k}$ where, for all $k\geq 0$,*

$$
Q_{2}^{k} :=\{l_{k}^{\prime}+i\varepsilon\cdot p_{2}\mid(i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}+i\varepsilon\cdot p_{2}\leq l_{k+1}^{\prime}-p_{2})\}.
$$

*Moreover,*

$$
Q_{1}:=Q_{2}^{0}\cup\{l_{k}^{\prime}\mid k\geq 1\}\,.
$$

Within the definition of stratified policies and in Section 6, $Q_{j}$ is the set of allowed start times for jobs of type $j$. To ensure that the dynamic-programming algorithm of Section 6 works as intended, note that the following holds.

###### Lemma 3.16.

*Let $t\in Q_{2}$. If there is a $t^{\prime}\in Q_{1}$ such that $t<t^{\prime}<t+p_{2}$, then $t\in Q_{1}$.*

Note that, by construction of $\mbox{\({\mathcal{S}}\)}^{4}$ and $Q_{1}$, any type-$1$ job starts at a timepoint in $Q_{1}$. In fact, it is not difficult to see that also jobs of type $2$ start at timepoints in $Q_{2}$.

###### Lemma 3.17.

*In $\mbox{\({\mathcal{S}}\)}^{4}$, any job of type $j\in\{1,2\}$ starts at a timepoint in $Q_{j}$.*

###### Lemma 3.18.

$\mbox{\({\mathcal{S}}\)}^{4}$ *is stratified with respect to $(Q_{1},Q_{2})$ and $(p_{1},p_{2})$.*

We remark that using a grid of width $p_{2}$ would be sufficient, but using a grid of width $\varepsilon p_{2}$ allows us to generalize our approach more smoothly.

### 3.5 Putting all phases together

The main theorem of this section now follows by combining Lemma 3.2, and Lemma 3.13 (for feasibility, existence of a non-anticipatory policy, and start times) as well as Lemma 3.18 (for the policy being stratified).

###### Theorem 3.19.

*Let $\varepsilon\leq 3/10$. Consider an input where jobs come from two distinct types with size parameters $p_{1}>p_{2}$ and $p_{2}\leq\varepsilon^{2}p_{1}$. Then for any non-anticipatory and non-idling policy $\Pi$, there exists a corresponding non-anticipatory (possibly idling) stratified policy $\Pi^{\prime}$ such that for each realization on which the policies produce respective schedules $\mbox{\({\mathcal{S}}\)}=\mbox{\({\mathcal{S}}\)}(\Pi)$ and $\mbox{\({\mathcal{S}}\)}^{\prime}=\mbox{\({\mathcal{S}}\)}(\Pi^{\prime})$, for each job $J$ holds that*

$$
S_{J}^{\prime}\leq(1+3(1+\varepsilon)\varepsilon)(1+5\varepsilon)S_{J}=(1+O(\varepsilon))S_{J}\,.
$$

## 4 Structural Theorem for $n$ Job Types

In this section, we extend the ideas of Section 3 to the general case with $n$ job types with size parameters $p_{1}>p_{2}>\dots>p_{n}$. We still assume that

$$
p_{j}\leq\varepsilon^{2}p_{j-1}\ \text{for}\ j=2,\dots,n\,, \tag{2}
$$

which we call *$\varepsilon^{2}$-separated types*. We show how to get rid of this assumption in Section 5. Recall that jobs of the same type are indexed by increasing order of probabilities. Furthermore, we assume for the remainder of this section that job sizes divide each other.

###### Lemma 4.1.

*When types are $\varepsilon^{2}$-separated, at an increase in expected cost of a factor at most $(1+\varepsilon)$, one may assume that $p_{j}$ divides $p_{j-1}$ for all $j\in\{2,\dots,n\}$.*

We next define *stratified policies* for $n$ types as a generalization of stratified policies for two types. Then, we show how to construct a policy $\Pi^{\prime}$ from $\Pi$, again in four consecutive phases, such that $\Pi^{\prime}$ is stratified and has total expected cost not much higher than policy $\Pi$. Before giving the technical details, let us sketch the general idea and nomenclature.

With more than two job types, more than two time discretizations are necessary. Namely, in steps of size $\varepsilon p_{j}$ for each type $j$. The roles of the job types which used to be long sizes $p_{1}$, which we simulated exactly as in the original policy, and short sizes $p_{2}$, for which we made sure to get ahead in processing their volume, now will change over time. We call these jobs *ahead* jobs and *on-par* jobs, respectively. Jobs of type $j\in\{1,\dots,n\}$ are on-par jobs roughly until time $p_{j-1}$, and they are ahead jobs after that. Intuitively, our policy ensures that we have always processed enough extra volume of all ahead types in comparison to the optimal policy such that we can replicate what the optimal policy does for the on-par jobs, before processing additional ahead jobs. To accommodate this, we generate the necessary idle time in Phase 1 by inserting idle intervals for the different types. We process specific volumes of ahead types in (subintervals of) these intervals in Phase 2. This ensures that we can build a “stratified” version of the optimal policy that can simulate the processing of the on-par jobs according to what the optimal policy does. As in the two-types setting, in order to avoid technical complications such as, e.g., jobs “crossing” the respective time discretizations, we stretch the intervals of the time discretizations in Phase 3. This provides space to ensure that the processing of any ahead job does not extend beyond an allowed start time of an on-par job. In turn, this allows to start the on-par jobs at “their” time points, and specifically also before the ahead jobs in the respective intervals. This (local) reordering is done in Phase 4. We show that the resulting schedule also aligns the start times of the ahead jobs to their allowed start times as required by the definition of a stratified policy (see below).

###### Definition 4.2 (Stratified policy for $\varepsilon^{2}$-separated job types).

*Given point sets $Q_{n}\supseteq\dots\supseteq Q_{1}\ni 0$ and *threshold points* $p_{1}^{\circ}\in Q_{1},\dots,p_{n}^{\circ}\in Q_{n}$, we say policy $\Pi$ is *stratified with respect to $(Q_{1},\dots,Q_{n})$ and $(p^{\circ}_{1},\dots,p^{\circ}_{n})$* if it satisfies the following properties.*

- (i) *If* $\Pi$ *starts a job* $J$ *of type* $j$ *at time* $t$*, then* $t\in Q_{j}$*.*
- (ii) *If* $\Pi$ *starts a job* $J$ *of type* $j$*, and* $J$ *is long, then* $\Pi$ *starts no job on the same machine between* $c_{J}$*, the completion time of* $J$*, and* $t^{\prime}:=\min\{t\in Q_{j}\mid t\geq\max\{p_{j}^{\circ},c_{J}\}\}$*, the next time point from* $Q_{j}$ *after* $p_{j}^{\circ}$*.*
- (iii) $\Pi$ *starts jobs of the same type in order of index.*

We define the time points $Q_{1},\dots,Q_{n}$ in the last of the four phases. In each of the four phases, we again first define a stochastic schedule and only later argue that there exists a non-anticipatory policy that computes this stochastic schedule. The first stochastic schedule is $\mbox{\({\mathcal{S}}\)}=\mbox{\({\mathcal{S}}\)}(\Pi)$, $\Pi$ being an optimal scheduling policy.

### 4.1 Phase $1$: Generating idle time

In this phase, we insert an idle interval on every machine around time $p_{j}$ for each job type that is an ahead job from time $p_{j}$ onward, i.e., all types $j^{\prime}>j$. These idle times are reserved for processing jobs of those types in order to get ahead on them.

Consider job $J$ of type $j$ and let $S_{J}$ be its stochastic start time in ${\mathcal{S}}$.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$:** Start job $J$ at time

$$
S_{J}^{1}=\begin{cases}S_{J}&\text{if \(S_{J}<p_{n-1}\)}\\
S_{J}+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=j}^{n-1}(n-j^{\prime}+3)p_{j^{\prime}}&\text{if \(j\in\{2,\dots,n-1\}\), s.t.\ \(p_{j}\leq S_{J}<p_{j-1}\)}\\
S_{J}+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=1}^{n-1}(n-j^{\prime}+3)p_{j^{\prime}}&\text{if \(p_{1}\leq S_{J}\)}\end{cases}
$$

on the same machine as in ${\mathcal{S}}$.

In the following, let $C^{\star}_{i}(j)$ be the first completion time at or after $p_{j}$ on machine $i$ in ${\mathcal{S}}$. Schedule $\mbox{\({\mathcal{S}}\)}^{1}$ creates idle-time intervals on every machine $i$ and for each $j\in\{1,\dots,n-1\}$ of the form $[C^{+}_{i}(j),S^{+}_{i}(j))$, where

$$
C^{+}_{i}(j)=C^{\star}_{i}(j)+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=j+1}^{n-1}(n-j^{\prime}+3)p_{j^{\prime}}\,,
$$

and

$$
S^{+}_{i}(j):=\begin{cases}C^{+}_{i}(j^{\prime})+(1+\varepsilon)\varepsilon(n-j^{\prime}+3)p_{j^{\prime}}&\text{if \(j^{\prime}\in\{2,\dots,n-1\}\),
s.t.\ \(p_{j^{\prime}}\leq C^{\star}_{i}(j)<p_{j^{\prime}-1}\)}\\
C^{+}_{i}(1)+(1+\varepsilon)\varepsilon(n+2)p_{1}&\text{if \(p_{1}\leq C^{\star}_{i}(j)\)}\end{cases}\,.
$$

If on some machine $i$ no job ends after time $p_{j}$, creating idle intervals past $p_{j}$ on that machine is unnecessary, and one may think of $C^{\star}_{i}(j)=\infty$. To understand what this means, observe that $C^{+}_{i}(j)$ is just the completion time of the first job that ends past $p_{j}$, plus the idle times that have been inserted for all smaller job types before. As to $S^{+}_{i}(j)$ note that, if a single job $J$ starts its processing on machine $i$ before $p_{j}$ and completes after $p_{j^{\prime}}>p_{j}$, then $C^{\star}_{i}(j)=\dots=C^{\star}_{i}(j^{\prime})$. In that case, all the corresponding idle intervals are nested, i.e., $C^{+}_{i}(j)<\dots<C^{+}_{i}(j^{\prime})$ and $S^{+}_{i}(j)=\dots=S^{+}_{i}(j^{\prime})$.

Next, we argue about the properties of the corresponding policy.

###### Lemma 4.3.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$ is feasible, and there exists a policy $\Pi^{1}$ such that $\mbox{\({\mathcal{S}}\)}(\Pi^{1})=\mbox{\({\mathcal{S}}\)}^{1}$, and for every job $J$, $S_{J}^{1}\leq(1+(2n+4)(1+\varepsilon)\varepsilon)S_{J}$.*

### 4.2 Phase $2$: (Partially) filling the idle time

In the two-type case, we only introduced idle time after $p_{1}$, the largest possible processing time. However, when we have more than two types, we need to introduce idle time before $p_{j}$ for $j\in\{1,\dots,n-2\}$. In turn, it is possible that some job $J$ with $S_{J}<p_{j}$ has $S_{J}^{1}>p_{j}$. This results in a situation where in some, relatively small, interval after $p_{j}$, we may want to simulate what $\Pi$ does just before $p_{j}$. If this includes starting jobs of type $j$, the interval just after $p_{j}$ needs time points in $Q_{j}$ (as in the definition of a stratified policy (Def. 4.2)) that are less than $\varepsilon p_{j}$ apart. We resolve this issue by introducing for all $j\in\{1,\dots,n\}$, $p_{j}^{*}=p_{j}+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=j+1}^{n-1}(n-j^{\prime}+3)p_{j^{\prime}}$, which is $p_{j}$ shifted by the maximum amount of introduced idle time before it and equal to $C^{+}_{i}(j)$ if $C^{\star}_{i}(j)=p_{j}$. This ensures that any job that starts before $p_{j}$ in $\Pi$ starts before $p_{j}^{*}$ in $\Pi^{1}$.

In this phase, we transform $\mbox{\({\mathcal{S}}\)}^{1}$ into $\mbox{\({\mathcal{S}}\)}^{2}$ by partially filling the newly created idle intervals $[C^{+}_{i}(j),S^{+}_{i}(j))$ with a specific volume of jobs of each ahead type. This results in a policy that, after some specific time point, has an information surplus (compared to $\Pi^{1}$) regarding the realizations of such jobs, which in turn allows us to “rearrange” some jobs later.

For each machine $i$, let $\mathcal{J}_{i}=\{j\in\{1,\dots,n-1\}\;|\;\nexists j^{\prime}<j,\,C^{\star}_{i}(j^{\prime})=C^{\star}_{i}(j)\}$, the set of job types that correspond to inclusion-wise minimal intervals $[C^{+}_{i}(j),S^{+}_{i}(j))$.

###### Definition 4.4 (Ahead and on-par types).

*At time $t$, we say that type $j\in\{2,\dots,n\}$ is an *ahead type* if $t\geq p_{j-1}^{*}$. All types that are not ahead types at $t$ are *on-par types* at $t$. Additionally, we say that a job $J$ of type $j$ is an *ahead job* if $j$ is an ahead type at time $S^{1}_{J}$, the start time of $J$, and, similarly, that it is an *on-par job* if $j$ is on-par at time $S^{1}_{J}$.*

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$:** For each machine $i$, copy $\mbox{\({\mathcal{S}}\)}^{1}$ up to time $C^{+}_{i}(n-1)$. For each $j\in\mathcal{J}_{i}$, we reserve spaces in the interval of length $\sum_{k=j+1}^{n}\lfloor\frac{\varepsilon p_{j}}{p_{k}}+1\rfloor p_{k}$ that starts at $C^{+}_{i}(j)+2(1+\varepsilon)\varepsilon p_{j}$ on machine $i$. Specifically, for all $k\in\{j+1,\dots,n\}$ (in that order and without gaps), we place $\lfloor\frac{\varepsilon p_{j}}{p_{k}}+1\rfloor$ consecutive type-$k$ spaces, i.e., all ahead types. Now, consider a time $t\geq C^{+}_{i}(n-1)$, s.t. $t\notin\bigcup_{j=1}^{n-1}[C^{+}_{i}(j),S^{+}_{i}(j))$, where $\mbox{\({\mathcal{S}}\)}^{1}$ starts a job $J$ on machine $i$. There are three cases: • If $J$’s type is on-par at time $t$, then in $\mbox{\({\mathcal{S}}\)}^{2}$, job $J$ is also started on machine $i$ at time $t$. • If $J$’s type is ahead at time $t$ and long, then in $\mbox{\({\mathcal{S}}\)}^{2}$, we reserve a type-$k$-space $[t,t+p_{k})$ on machine $i$. • If $J$’s type is ahead at time $t$ and short, then we ignore it (for now). The stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is then obtained by filling, for all $j\in\{1,\dots,n\}$, the type-$j$ spaces with the unscheduled type-$j$ jobs and one additional dummy job of type $j$ that is always long, i.e., it is last among type-$j$ jobs to be filled, and its completion time does not contribute to the objective function.

Note that no jobs start in the interval $[C^{+}_{i}(j),S^{+}_{i}(j))$ in $\mbox{\({\mathcal{S}}\)}^{1}$ for any $i$ or $j$, so the definition of $\mbox{\({\mathcal{S}}\)}^{2}$ considers all jobs started by $\mbox{\({\mathcal{S}}\)}^{1}$. Moreover, if several idle intervals are nested, $\mbox{\({\mathcal{S}}\)}^{2}$ only fills the smallest one.

We introduce the type-$j$ dummy job to ensure that one space is reserved in this and subsequent schedules where zero-length type-$j$ jobs that are not followed by a long type-$j$ job can be started.

In this phase and the next one, we do not specifically argue that there is a (non-anticipatory) policy that computes $\mbox{\({\mathcal{S}}\)}^{2}$, or that the cost of $\mbox{\({\mathcal{S}}\)}^{2}$ is reasonably bounded, even though these statements hold. We later argue that analogous statements hold after Phase $4$. To this end, we prove a lemma, for which we let $V_{j}(t,i,\mbox{\({\mathcal{S}}\)})$ be the (stochastic) total type-$j$ volume processed up to time $t$ by schedule ${\mathcal{S}}$ on machine $i$.

###### Lemma 4.5.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is feasible.*

###### Lemma 4.6.

*The following hold:*

- (i) *For any time* $t\geq 0$*, the number of on-par jobs of type* $j$ *that* $\mbox{\({\mathcal{S}}\)}^{2}$ *has started on machine* $i$ *at time* $t$ *is equal to the number of on-par jobs of type* $j$ *that* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started on machine* $i$ *by time* $t$*.*
- (ii) *For any* $t\geq S^{+}_{i}(k)$ *and type* $j$ *that is ahead at* $p^{*}_{k}$*: if* $\mbox{\({\mathcal{S}}\)}^{2}$ *has not started all type-*$j$ *jobs by* $t$*, then* $V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{2})>V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{k}$*.*
- (iii) *In* $\mbox{\({\mathcal{S}}\)}^{2}$*, machine* $i$ *is idle throughout* $[C^{+}_{i}(j),C^{+}_{i}(j)+2(1+\varepsilon)\varepsilon p_{j})$ *and* $[S^{+}_{i}(j)-(1+\varepsilon)\varepsilon p_{j},S^{+}_{i}(j))$*, for all* $j\in\{1,\dots,n-1\}$*.*
- (iv) *In* $\mbox{\({\mathcal{S}}\)}^{2}$*, machine* $i$ *does not start any jobs in* $[p_{j}^{*},C^{+}_{i}(j))$*, for all* $j\in\{1,\dots,n-1\}$*.*

###### Lemma 4.7.

*The total volume of ahead jobs started on a machine $i$ under $\mbox{\({\mathcal{S}}\)}^{2}$ in an interval $I_{k}$ of type $j$ is strictly less than $(1+\varepsilon)\varepsilon p_{j}$ and, if $\mbox{\({\mathcal{S}}\)}^{2}$ starts a long on-par job on $i$ within $I_{k}$, then it is strictly less than $\varepsilon p_{j}$.*

### 4.3 Phase $3$: Extending Intervals

To define the next phase, we first partition $[0,\infty)$ into intervals. The intervals differ in length depending on the types that are ahead and on par. Therefore, we distinguish them based on $p^{*}_{j}$.

We specify the intervals by their left endpoint. The first is $l_{0}:=0$. For all $j=n-1,\dots,2$, the next left endpoints are at $p^{*}_{j}$, plus multiples of $\varepsilon p_{j}$, as long as this is strictly smaller than $p^{*}_{j-1}-\varepsilon p_{j}$. If $t$ denotes the *last* such point strictly smaller than $p^{*}_{j-1}-\varepsilon p_{j}$, we add another left endpoint at $t+(p^{*}_{j-1}-t)/2$. By doing this, we ensure a lower bound on *all* interval lengths.

Finally, we start at $p^{*}_{1}$ and space time points $\varepsilon p_{1}$ apart from then on, indefinitely. We denote these points $l_{0},l_{1},\dots$, indexed in increasing value. Further, we let $I_{k}=[l_{k},l_{k+1})$, $k\geq 0$, be the corresponding time intervals in between. We say that the type of an interval $I_{k}$ is $j$ if $I_{k}\subseteq[p_{j}^{*},p_{j-1}^{*}]$ for $j\in\{2,\dots,n\}$, and its type is $1$ if $I_{k}\subseteq[p_{1}^{*},\infty)$. Note that all type-$j$ intervals, $j\in\{2,\dots,n\}$ have length between $\varepsilon p_{j}/2$ and $\varepsilon p_{j}$.

Observe that in $\mbox{\({\mathcal{S}}\)}^{2}$ it is possible that a single ahead job is processed in two consecutive intervals. As preparation for the next phase, we insert idle time, such that this is no longer the case. In addition, and in anticipation of satisfying the second property of a stratified policy, we ensure that, after the completion time on machine $i$ of any long job of a type that is on-par at its start time, there is sufficient time where no job starts on machine $i$. For these reasons, we generously extend intervals by a $(1+5\varepsilon)$ factor. Formally, for $I_{k}=[l_{k},l_{k+1})$ with $k\geq 0$, let $I_{k}^{\prime}:=[l_{k}^{\prime},l_{k+1}^{\prime})$ with $l_{k}^{\prime}:=(1+5\varepsilon)l_{k}$.

To keep track of how time points in different schedules correspond to each other, for any two phases $i$ and $j$, we define the function $f^{i\to j}:\mathbb{R}_{\geq 0}\to\mathbb{R}_{\geq 0}$ that maps any time in $\mbox{\({\mathcal{S}}\)}^{i}$ to a corresponding time point in $\mbox{\({\mathcal{S}}\)}^{j}$. In particular, for $i,j\in\{1,2,3\}$ and some time $t$, the function $f^{i\to j}$ keeps the distance from the left endpoint of the ambient interval fixed (where we use $I_{0},I_{1},\dots$ for $\mbox{\({\mathcal{S}}\)}^{1},\mbox{\({\mathcal{S}}\)}^{2}$ and $I_{0}^{\prime},I_{1}^{\prime},\dots$ for $\mbox{\({\mathcal{S}}\)}^{3}$). It is sufficient to give a formal definition for consecutive phases; the other functions can be obtained by composition:

$$
\begin{align*}
f^{1\to 2} & =f^{2\to 1}\text{ is the identity,} \\
f^{2\to 3}(t) & =l^{\prime}_{k}+(t-l_{k})\text{ where \(k=\max\{k^{\prime}\mid l_{k^{\prime}}\leq t\}\),} \\
f^{3\to 2}(t) & =\inf\{t^{\prime}\mid f^{2\to 3}(t^{\prime})\geq t\}=\min\{l_{k}+(t-l^{\prime}_{k}),l_{k+1}\}\text{ where \(k=\max\{k^{\prime}\mid l^{\prime}_{k^{\prime}}\leq t\}\).}
\end{align*}
$$

Clearly, all of these functions are non-decreasing. We now generalize Definition 4.4, such that it works in the next phases.

###### Definition 4.8 ((Generalization of) Ahead and on-par types).

*In $\mbox{\({\mathcal{S}}\)}^{i}$, at time $t$, we say that type $j\in\{1,\dots,n\}$ is an *ahead type* if $f^{i\to 1}(t)\geq p_{j-1}^{*}$, otherwise it is an *on-par type*. Additionally, we say that a job $J$ of type $j$ is an *ahead job* if $j$ is an ahead type at time $S^{i}_{J}$, the start time of $J$, and, similarly, that it is an *on-par job* if $j$ is on-par at time $S^{i}_{J}$.*

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{3}$:** Every job started in $\mbox{\({\mathcal{S}}\)}^{2}$ at time $t$ is started in $\mbox{\({\mathcal{S}}\)}^{3}$ at time $f^{2\to 3}(t)$ on the same machine.

We argue that the resulting schedule $\mbox{\({\mathcal{S}}\)}^{3}$ is still feasible, that ahead jobs are processed completely within a single interval, and that after the completion time of each long on-par job there is a specific period of idleness on that machine. Furthermore, we show that an adapted version of Lemma 4.6 still holds.

###### Lemma 4.9.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{3}$ is feasible.*

###### Lemma 4.10.

*Consider any long job $J$ of an on-par type $j$. Let $i$ be the machine on which $J$ is scheduled in $\mbox{\({\mathcal{S}}\)}^{3}$, and let $C^{3}_{J}\in I_{\ell}^{\prime}$. If $C_{J}^{3}<f^{2\to 3}(p_{j}^{*})$, under $\mbox{\({\mathcal{S}}\)}^{3}$, machine $i$ does not start any jobs in $[C_{J}^{3},\max\{l_{\ell+1}^{\prime},f^{2\to 3}(p_{j}^{*})\})$ and neither in the interval after that (this is the interval starting at $\max\{l_{\ell+1}^{\prime},f^{2\to 3}(p_{j}^{*})\}$).*

###### Lemma 4.11.

*Consider any machine $i$ in $\mbox{\({\mathcal{S}}\)}^{3}$. The following hold:*

- (i) *For any time* $t\geq 0$*, and any on-par type* $j$*,* $\mbox{\({\mathcal{S}}\)}^{3}$ *has started exactly the same number of type* $j$ *jobs at time* $t$ *on machine* $i$ *as* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started at time* $f^{3\to 1}(t)$ *on machine* $i$*.*
- (ii) *For any* $t\geq f^{2\to 3}(S_{i}^{+}(k))$ *and type* $j$ *that is ahead at* $p^{*}_{k}$*: if* $\mbox{\({\mathcal{S}}\)}^{3}$ *has not started all type-*$j$ *jobs by* $t$*, then*

  $$
  V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{3})>V_{j}(f^{3\rightarrow 1}(t),i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{k}\,.
  $$
- (iii) *Let* $S_{i}^{+}(k)\in I_{\ell}$*. Schedule* $\mbox{\({\mathcal{S}}\)}^{3}$ *does not start any jobs on machine* $i$ *in* $I_{\ell-1}^{\prime}$*.*

The following lemma directly follows by Lemma 4.7 and the fact that any job is started in the same interval and machine under $\mbox{\({\mathcal{S}}\)}^{3}$ as it was under $\mbox{\({\mathcal{S}}\)}^{2}$.

###### Lemma 4.12.

*The volume of ahead jobs started on machine $i$ within an interval $I_{k}^{\prime}$ of type $j$ under $\mbox{\({\mathcal{S}}\)}^{3}$ is strictly less than $(1+\varepsilon)\varepsilon p_{j}$, and if a long on-par job starts on $i$ within $I_{k}^{\prime}$, then it is even strictly less than $\varepsilon p_{j}$.*

### 4.4 Phase $4$: Reordering jobs

We define $f^{3\to 4}=f^{4\to 3}$ as the identity. To obtain $\mbox{\({\mathcal{S}}\)}^{4}$ from $\mbox{\({\mathcal{S}}\)}^{3}$, we reorder jobs so that every on-par job $J$ with $S^{3}_{J}\in I^{\prime}_{k}$, $k\geq 1$, starts at the left endpoint of the corresponding interval, i.e., $S^{4}_{J}=l_{k}^{\prime}$. Intuitively the reason behind this is that it allows us to align start times to times $Q_{1},\dots,Q_{n}$ (yet to be defined) to satisfy the definition of a stratified schedule. When all long ahead jobs have the same size, as was the case in the previous section, then it is easy to make the correct reservations for spaces for the ahead jobs. When long ahead jobs can have different sizes, we need to be careful on how we schedule those so that they still align to the points in $Q_{1},\dots Q_{n}$ (to be defined shortly). We resolve this by greedily reserving the corresponding spaces from largest to smallest across all machines. This may result in volume of some type being processed on different machines under $\mbox{\({\mathcal{S}}\)}^{3}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ within an interval, which additionally exacerbates the proofs.

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$:** Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$ is identical to $\mbox{\({\mathcal{S}}\)}^{3}$ in $I_{0}^{\prime}$. Consider any other interval $I^{\prime}_{k}$ with $k\geq 1$. For any machine $i$, let $\mathcal{J}_{k}^{o}(i)$ and $\mathcal{J}_{k}^{a}(i)$ be the sets of jobs of on-par and ahead types, respectively, that $\mbox{\({\mathcal{S}}\)}^{3}$ starts in $I_{k}^{\prime}$ on $i$. Then, $\mbox{\({\mathcal{S}}\)}^{4}$ starts all jobs of $\mathcal{J}_{k}^{o}(i)$ on machine $i$ at $l_{k}^{\prime}$, the left endpoint of $I_{k}^{\prime}$. Let $n_{j}(\mathcal{J}_{k}^{a}(i))$ be the number of long type-$j$ jobs contained in $\mathcal{J}_{k}^{a}(i)$. There are two cases for handling $\mathcal{J}_{k}^{a}(i)$: (i) If $\mathcal{J}_{k}^{o}(i)$ contains no long on-par job, then for each ahead type $j$, we reserve $n_{j}(\mathcal{J}_{k}^{a}(i))$ many type-$j$ spaces in $I_{k}^{\prime}$. (ii) Otherwise, let $J^{*}$ be the (only) long on-par job in $\mathcal{J}^{o}_{k}(i)$. (Note that this is the last job that $\mbox{\({\mathcal{S}}\)}^{3}$ starts in $I^{\prime}_{k}$ on machine $i$.) Let $\ell$ be the index of the interval such that $C_{J^{*}}^{4}\in I_{\ell}^{\prime}$. For each ahead type $j$, we reserve $n_{j}(\mathcal{J}_{k}^{a}(i))$ type-$j$ spaces in $I_{\ell+1}^{\prime}$. Now, for each interval $I_{k}^{\prime}$, consider the subset of machines $M^{*}_{k}$ on which no long on-par jobs are processed after the above shift of their start times, and consider the total number of reserved spaces for each type of ahead jobs in $I_{k}^{\prime}$ over all machines. We greedily schedule these reserved spaces in order of size, large to small, on the machines in $M^{*}_{k}$. This is known as LPT scheduling. That is, at the earliest time where nothing is reserved on the machines in $M^{*}_{k}$, we reserve the next largest space. We repeat this until all spaces have been reserved on the machines in $M^{*}_{k}$. Finally, $\mbox{\({\mathcal{S}}\)}^{4}$ is obtained by filling the type-$j$ spaces for each ahead type $j$, as per Definition 2.3.

###### Lemma 4.13.

*In $\mbox{\({\mathcal{S}}\)}^{4}$, the execution of any ahead job is completely in an interval $I_{k}^{\prime}$.*

###### Proof.

Let $j$ be the type of interval $I_{k}^{\prime}$, i.e., $|I_{k}|=\varepsilon p_{j}$. We first argue that the total volume of spaces that need to be reserved in $I_{k}^{\prime}$ does not exceed $(1+\varepsilon)\varepsilon p_{j}|M_{k}^{*}|$. Consider any machine $i\in M_{k}^{*}$. There are two cases in which we might reserve spaces on $i$: when under $\mbox{\({\mathcal{S}}\)}^{3}$ no long on-par jobs are processed during $I_{k}^{\prime}$ on $i$, or when under $\mbox{\({\mathcal{S}}\)}^{4}$ a long on-par job completes during $I_{k-1}^{\prime}$ on $i$. For each of these cases, we argue that, for a machine $i$ satisfying the condition, the volume of spaces that need to be reserved in $I_{k}^{\prime}$ (on the machines $M_{k}^{*}$) induced by $i$ is bounded by $(1+\varepsilon)\varepsilon p_{j}$.

- Case 1: If no long on-par job is processed on machine $i$ during interval $I_{k}^{\prime}$ under $\mbox{\({\mathcal{S}}\)}^{3}$, then the total volume of spaces reserved in $I_{k}^{\prime}$ induced by $i$, is at most the total volume of ahead jobs processed during $I_{k}^{\prime}$ on $i$ under $\mbox{\({\mathcal{S}}\)}^{3}$, which by Lemma 4.12 is at most $(1+\varepsilon)\varepsilon p_{j}$.
- Case 2: If a long on-par job $J$ which is processed on machine $i$ has $C_{J}^{4}\in I_{k-1}^{\prime}$ and $S_{J}^{4}\in I_{\ell}^{\prime}$ under $\mbox{\({\mathcal{S}}\)}^{4}$, then $I_{\ell}^{\prime}$ has type $j^{\prime}\leq j$. Therefore, the total volume of spaces reserved in $I_{k}^{\prime}$ induced by $i$, is at most the total volume of ahead jobs processed during $I_{\ell}^{\prime}$ on $i$ under $\mbox{\({\mathcal{S}}\)}^{3}$, which by Lemma 4.12 is at most $\varepsilon p_{j}$.

Summing over all machines in $M^{*}_{k}$ proves that the total volume does not exceed $(1+\varepsilon)\varepsilon p_{j}|M_{k}^{*}|$.

Now, we prove that the total volume of the spaces that is reserved in order of size, falls completely within $I_{k}^{\prime}$. That is, the latest right endpoint of a reserved space, call it *makespan*, is not larger than $l^{\prime}_{k+1}$. To this end, note that under $\mbox{\({\mathcal{S}}\)}^{3}$ the total volume of these reserved spaces fits in $|M^{*}_{k}|$ intervals of length $(1+\varepsilon)\varepsilon p_{j}$. For the greedy LPT scheduling of the type-$j$ spaces in $\mbox{\({\mathcal{S}}\)}^{4}$, it is easy to establish an upper bound on the makespan of this schedule: It is bounded by the sum of the shortest possible makespan, plus the length of the latest space, the one that defines the makespan. Therefore, since all spaces have length at most $\varepsilon^{2}p_{j}$, the makespan is bounded from above by $l^{\prime}_{k}+(1+2\varepsilon)\varepsilon p_{j}\leq l^{\prime}_{k}+(1+5\varepsilon)\varepsilon p_{j}\leq l^{\prime}_{k+1}$.

Finally, note that by our filling procedure any ahead job is completely processed within a space of its type, and thus the proof is complete. ∎

In fact, if no long on-par jobs are processed by machine $i$ in $I_{k}^{\prime}$, the following follows from the proof of Lemma 4.13.

###### Corollary 4.14.

*If machine $i$ does not process any long on-par jobs in a type-$j$ interval $I_{k}^{\prime}$ under $\mbox{\({\mathcal{S}}\)}^{4}$, then $i$ is idle during the interval $(l_{k+1}^{\prime}-3\varepsilon^{2}p_{j},l_{k+1}^{\prime})$.*

We further analyze Phase 4. For any machine $i$, we define a number of time points: Let $x_{i,h}$ be the start time of the $h$-th long on-par job, $J$, that $\mbox{\({\mathcal{S}}\)}^{4}$ starts on machine $i$. Note that since at time $0$ all jobs are on-par, $x_{i,1}=0$. Furthermore, recall that $\ell$ is the index such that $C_{J}^{4}\in I_{\ell}^{\prime}$. Define $y_{i,h}$ to be $l_{\ell+2}^{\prime}$. If less than $h$ many long on-par jobs start on machine $i$ in $\mbox{\({\mathcal{S}}\)}^{4}$, define $x_{i,h}=y_{i,h}=\infty$. Let $j$ be the type of the interval that $J$ starts in, i.e., the interval of which $x_{i,h}$ is the left endpoint. By Lemma 4.10 and 4.12, and the construction of $\mbox{\({\mathcal{S}}\)}^{4}$, since the interval that ${J}$ starts in under $\mbox{\({\mathcal{S}}\)}^{4}$ contained a total volume of ahead jobs under $\mbox{\({\mathcal{S}}\)}^{3}$ of less than $\varepsilon p_{j}$ and thus also under $\mbox{\({\mathcal{S}}\)}^{1}$, the following holds.

###### Fact 4.15.

*For any machine $i$, ahead (at $x_{i,h}$) type $j$, and $h\geq 1$, it holds that*

$$
V_{j}(f^{4\to 1}(y_{i,h}),i,\mbox{\({\mathcal{S}}\)}^{1})-V_{j}(f^{4\to 1}(x_{i,h}),i,\mbox{\({\mathcal{S}}\)}^{1})<\varepsilon p_{k}\,,
$$

*where $k$ is the type of the interval of which $x_{i,h}$ is the left endpoint.*

For all time points $t$, all types $j$, and any machine $i$, define $V^{*}_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{4})$ as the volume that $\mbox{\({\mathcal{S}}\)}^{4}$ processed by $t$ of type-$j$ jobs that $\mbox{\({\mathcal{S}}\)}^{3}$ processed on machine $i$.

We have the following crucial lemma.

###### Lemma 4.16.

*The following hold:*

- (i) *For any machine* $i$ *and any time* $t\geq 0$*, the number of on-par type-*$j$ *jobs that start on machine* $i$ *by time* $t$ *under* $\mbox{\({\mathcal{S}}\)}^{4}$ *is at least the number of type-*$j$ *jobs that start on machine* $i$ *by time* $f^{4\to 1}(t)$ *under* $\mbox{\({\mathcal{S}}\)}^{1}$*.*
- (ii) *For any* $t\geq f^{1\to 4}(S_{i}^{+}(k))$*, such that* $t=l_{\ell}^{\prime}$ *for some* $\ell\geq 1$*, and* $t\notin(x_{i,h},y_{i,h})$ *for any* $h\geq 1$*, and type* $j$ *that is ahead at* $p^{*}_{k}$*, if* $\mbox{\({\mathcal{S}}\)}^{4}$ *has not started all type-*$j$ *jobs by* $t$*, then*

  $$
  V^{*}_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{4})>V_{j}(f^{4\rightarrow 1}(t),i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p_{k}\,.
  $$

###### Proof.

Fix any machine $i$; we focus on that machine. Part (i) directly follows using that no on-par job is started later in $\mbox{\({\mathcal{S}}\)}^{4}$ than in $\mbox{\({\mathcal{S}}\)}^{3}$ and Lemma 4.11 (i).

Define $y_{i,0}=0$. To prove (ii), we show by induction that, for all $h\geq 1$, for any $t\in[y_{i,h-1},x_{i,h}]$, such that $t=l_{\ell}^{\prime}$ for some $\ell\geq 1$, and any type $j$, we have

$$
V^{*}_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{4})=V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{3})\,.
$$

Then, the lemma follows from Lemma 4.11.

For $h=1$, note that $t=y_{i,0}=x_{i,1}=0$ and the statement follows trivially. For the induction step, notice that, for any $h$, within the interval $[x_{i,h},y_{i,h})$ we have that, for any type $j$,

$$
V^{*}_{j}(y_{i,h},i,\mbox{\({\mathcal{S}}\)}^{4})-V^{*}_{j}(x_{i,h},i,\mbox{\({\mathcal{S}}\)}^{4})=V_{j}(y_{i,h},i,\mbox{\({\mathcal{S}}\)}^{3})-V_{j}(x_{i,h},i,\mbox{\({\mathcal{S}}\)}^{3})\,,
$$

by construction. Therefore, for $t=y_{i,h}$,

$$
V^{*}_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{4})=V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{3})\,.
$$

Furthermore, for any $[l_{\ell}^{\prime},l_{\ell+1}^{\prime})\subseteq[y_{i,h},x_{i,h+1}]$ and any type $j$ we have

$$
V^{*}_{j}(l_{\ell+1}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})-V^{*}_{j}(l_{\ell}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})=V_{j}(l_{\ell+1}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{3})-V_{j}(l_{\ell}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{3})
$$

by construction, and, since $y_{i,h}$ and $x_{i,h+1}$ are endpoints of intervals, the statement follows. ∎

Lemma 4.16 allows us to show the following central lemma.

###### Lemma 4.17.

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{4}$ is feasible, there exists a non-anticipatory policy $\Pi^{4}$ such that $S(\Pi^{4})=\mbox{\({\mathcal{S}}\)}^{4}$, and for each job $J$ it holds that $S_{J}^{4}\leq(1+5\varepsilon)S_{J}^{1}$.*

###### Proof.

We first show feasibility of $\mbox{\({\mathcal{S}}\)}^{4}$. Note that, by Lemma 4.11 and the fact that $\mbox{\({\mathcal{S}}\)}^{4}$ is identical to $\mbox{\({\mathcal{S}}\)}^{3}$ within $I_{0}^{\prime}$, we only have to make two observations.

The first observation is that the execution intervals of on-par jobs started on some machine $i$ at or after $f^{2\to 4}(S^{+}_{i}(n))$ are pairwise non-overlapping: Consider two on-par jobs $J$ and $J^{\prime}$ that start on the same machine $i$ under $\mbox{\({\mathcal{S}}\)}^{3}$ (and therefore also under $\mbox{\({\mathcal{S}}\)}^{4}$), such that $S_{J}^{4}\in I_{k}^{\prime}$ and $S_{J^{\prime}}^{4}\in I_{\ell}^{\prime}$. If $k=\ell$, then one of $J,J^{\prime}$ must be short and is started no later than the other one in both $\mbox{\({\mathcal{S}}\)}^{3}$ and $\mbox{\({\mathcal{S}}\)}^{4}$. If $k\neq\ell$, w.l.o.g. let $k<\ell$. By Lemma 4.10, we know that $C_{J}^{3}\in I_{z}$ with $z<\ell$ and thus also $C_{J}^{4}<S_{J^{\prime}}^{4}$, so the execution intervals are indeed non-overlapping.

The second observation is that all spaces created in the description of $\mbox{\({\mathcal{S}}\)}^{4}$ do not interfere with another space or execution interval of an on-par job, this is by construction and Lemma 4.13. Indeed, consider any long on-par job scheduled on machine $i$ in $\mbox{\({\mathcal{S}}\)}^{4}$ with $S_{J}^{4}\geq f^{2\to 4}(S^{+}_{i}(j))$. Then, Lemma 4.10 implies that no job is started in $\mbox{\({\mathcal{S}}\)}^{3}$ during $I_{\ell}^{\prime}\ni C^{3}_{j}$ and $I_{\ell+1}^{\prime}$. Hence, the spaces created within $I_{\ell+1}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$ can indeed all be created without conflicts.

So overall, the execution intervals of no pair of jobs intersects each other. Furthermore, by construction, $\mbox{\({\mathcal{S}}\)}^{4}$ starts all jobs. Therefore $\mbox{\({\mathcal{S}}\)}^{4}$ is feasible.

We next show that there exists a non-anticipatory policy $\Pi^{4}$ such that $S(\Pi^{4})=\mbox{\({\mathcal{S}}\)}^{4}$. First recall that we have only established an analogous statement for Phase 1 (in Lemma 4.3) and not for Phases 2 and 3. Also recall that $\mbox{\({\mathcal{S}}\)}^{1}$, $\mbox{\({\mathcal{S}}\)}^{2}$, $\mbox{\({\mathcal{S}}\)}^{3}$, and $\mbox{\({\mathcal{S}}\)}^{4}$ all start jobs identically during $I_{0}$, so $\Pi^{4}$ can simply simulate $\Pi^{1}$ during that interval. Further, during $I_{0}^{\prime}\setminus I_{0}$, $\mbox{\({\mathcal{S}}\)}^{4}$ does not start any jobs.

We prove the argument by induction on $j\in\{n,\dots,1\}$. By slight abuse of notation, assume that there exists a policy $\Pi^{4}$ such that $S(\Pi^{4})=\mbox{\({\mathcal{S}}\)}^{4}$ on the interval $[0,f^{2\to 4}(p_{j}^{*}))$. Note that the description of $\Pi^{4}$ for $I_{0}^{\prime}$ above, implies that such a policy exists up to $f^{2\to 4}(p_{n}^{*})$.

First we note that $\mbox{\({\mathcal{S}}\)}^{4}$ does not start any jobs in $[f^{2\to 4}(p_{j}^{*}),f^{2\to 4}(C^{+}_{i}(j)))$. We now only consider machines $i$ such that $f^{2\to 4}(C^{+}_{i}(j))<f^{2\to 4}(p_{j-1}^{*})$, since on machines for which this is not the case, no jobs are started under $\mbox{\({\mathcal{S}}\)}^{4}$ within $[f^{2\to 4}(p_{j}^{*}),f^{2\to 4}(p_{j-1}^{*}))$.

Next, the left endpoint of any space in $\mbox{\({\mathcal{S}}\)}^{4}$ within the interval $[f^{2\to 4}(C^{+}_{i}(j)),f^{2\to 4}(S^{+}_{i}(j))$ on any machine $i$ (those that stem from Phase 2) only depends on $C^{+}_{i}(j)$, which in turn only depends on the processing times of jobs started earlier. Hence, for any of these spaces, the non-anticipatory policy $\Pi^{4}$ can fill them just as described in $\mbox{\({\mathcal{S}}\)}^{4}$.

It remains to define $\Pi^{4}$ such that it starts the remaining jobs, i.e., those jobs that are started in $\mbox{\({\mathcal{S}}\)}^{4}$ on some machine $i$ within $[f^{2\to 4}(S^{+}_{i}(j)),f^{2\to 4}(p_{j-1}^{*}))$. Consider any interval $I_{k}^{\prime}$ of type $j$ that intersects $[f^{2\to 4}(S^{+}_{i}(j)),f^{2\to 4}(p_{j-1}^{*}))$. We make two claims:

- (i) All on-par jobs that start before time $l_{k}$ in $\mbox{\({\mathcal{S}}\)}^{1}$ start before time $l_{k}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$.
- (ii) All ahead jobs that start before time $l_{k+1}$ in $\mbox{\({\mathcal{S}}\)}^{1}$ start before time $l_{k}^{\prime}$ in $\mbox{\({\mathcal{S}}\)}^{4}$.

Indeed, (i) is implied by Lemma 4.16 (i). To see (ii), first note that it is sufficient to prove that, for each ahead type $j^{\prime}$, we have

$$
V_{j^{\prime}}^{*}(l_{k}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})>V_{j^{\prime}}(l_{k+1},i,\mbox{\({\mathcal{S}}\)}^{1})\,.
$$

We consider two cases, either $l_{k}^{\prime}\notin(x_{i,z},y_{i,z})$ for all $z\geq 1$, or there exists a $z\geq 1$ such that $l_{k}^{\prime}\in(x_{i,z},y_{i,z})$.

- If $l_{k}^{\prime}\notin(x_{i,z},y_{i,z})$ for all $z\geq 1$, then by Lemma 4.16 (ii) and the fact that $|I_{k}|=\varepsilon p_{j}$, we have that $V_{j^{\prime}}^{*}(l_{k}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})>V_{j^{\prime}}(l_{k+1},i,\mbox{\({\mathcal{S}}\)}^{1})$.
- If $l_{k}^{\prime}\in(x_{i,z},y_{i,z})$ for some $z\geq 1$, then $l_{k+1}^{\prime}<y_{i,z}$ since $y_{i,z}$ is the endpoint of some interval $I_{\ell}^{\prime}$. Hence, Lemma 4.16 (ii), applied to $x_{i,z}$, combined with Fact 4.15 implies that $V_{j^{\prime}}^{*}(l_{k}^{\prime},i,\mbox{\({\mathcal{S}}\)}^{4})>V_{j^{\prime}}(l_{k+1},i,\mbox{\({\mathcal{S}}\)}^{1})$.

Now, at time $l_{k}$, (i) and (ii) allow $\Pi^{4}$ to simulate $\Pi^{1}$ in the background in order to start jobs during $I_{k}$: Any on-par jobs that the simulation of $\Pi^{1}$ starts on some machine $\Pi^{4}$ starts in the same global order on the same machine at time $l_{k}^{\prime}$ (in accordance with $\mbox{\({\mathcal{S}}\)}^{4}$), by which it learns the realization, allowing it to continue the simulation. As a result of the simulation, $\Pi^{4}$ discovers $n_{j}(\mathcal{J}_{k}^{a}(i))$ for all machines $i$. It can therefore fill the corresponding spaces, which are described in the definition of $\mbox{\({\mathcal{S}}\)}^{4}$. Note that some of these spaces are only assigned to a later interval than $I_{k}^{\prime}$. It remains to argue for interval $[f^{2\to 4}(p_{1}^{*}),\infty)$, but the inductive step argument can also be used identically for this interval.

Finally, regarding the start times, we use the fact that $\mbox{\({\mathcal{S}}\)}^{1}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ are identical within $I_{0}$ (resp. $I_{0}^{\prime}$) as well as (i) and (ii) (for on-par and ahead jobs, respectively) to get that, for any job $J$, indeed $S_{J}^{4}\leq(1+5\varepsilon)S_{J}^{1}$. ∎

By construction we have the following property.

###### Lemma 4.18.

*Consider a long on-par job $J$ on machine $i$ with $C_{J}^{4}\in I_{k}^{\prime}$. Then $\Pi^{4}$ starts no jobs on $i$ during $I_{k}^{\prime}$.*

We are now ready to define the sets of time points $Q_{1},\dots,Q_{n}$, which are the time points at which a stratified policy can start jobs of the respective types. They are needed to define the dynamic program to solve for an optimal stratified policy.

###### Definition 4.19.

*Let $p_{j}^{\circ}=f^{2\to 4}(p_{j}^{*})$ and note that, since for some $k\geq 1$, $p_{j}^{*}=l_{k}$, for that same $k$, $p_{j}^{\circ}=l_{k}^{\prime}$, the left endpoint of an interval $I_{k}^{\prime}$.*

*Now, let*

$$
Q_{1}^{\prime}=\left\{l_{k}^{\prime}\geq p_{1}^{\circ}\,\middle|\,k\in\mathbb{N}_{0}\right\}\,,
$$

*for all $j\in\{2,\dots,n-1\}$,*

$$
Q_{j}^{\prime}=\left\{l_{k}^{\prime}\in[p_{j}^{\circ},p_{j-1}^{\circ})\,\middle|\,k\in\mathbb{N}_{0}\right\}\cup\left\{l_{k}^{\prime}+i\varepsilon p_{j}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{j-1}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{j}<l_{k+1}^{\prime}-p_{j})\right\}\,,
$$

*and*

$$
\begin{align*}
Q_{n}^{\prime} & =\{0\}\cup\left\{l_{k}^{\prime}\in[p_{n}^{\circ},p_{n-1}^{\circ})\,\middle|\,k\in\mathbb{N}_{0}\right\} \\
 & \qquad\cup\left\{l_{k}^{\prime}+i\varepsilon p_{n}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{n-1}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{n}<l_{k+1}^{\prime}-p_{j})\right\}\,.
\end{align*}
$$

*We are now ready to define the sets $Q_{j}$ recursively. Let*

$$
Q_{j}=\begin{cases}Q_{j}^{\prime}&\text{for \(j=n\),}\\
Q_{j}^{\prime}\cup(Q_{j+1}\cap[0,p_{j}^{\circ}))&\text{for \(j\in\{1,\dots,n-1\}\)}\,.\end{cases}
$$

Within the definition of stratified policies and in Section 6, $Q_{j}$ is the set of allowed start times for jobs of type $j$. To ensure that the dynamic programming algorithm of Section 6 works as intended, note that the following holds.

###### Lemma 4.20.

*Let $t\in Q_{j}$. If there is a $t^{\prime}\in Q_{j-1}$ such that $t<t^{\prime}<t+p_{j}$, then $t\in Q_{j-1}$.*

Note that, by construction of $\mbox{\({\mathcal{S}}\)}^{4}$, any on-par type-$j$ job starts at a timepoint in $Q_{j}$. In fact, it is not difficult to see that the ahead jobs of type $j$ also start at timepoints in $Q_{j}$.

###### Lemma 4.21.

*In $\mbox{\({\mathcal{S}}\)}^{4}$, any job of type $j$ starts at a timepoint in $Q_{j}$.*

###### Lemma 4.22.

$\mbox{\({\mathcal{S}}\)}^{4}$ *is stratified with respect to $(Q_{1},\dots,Q_{n})$ and $(p^{\circ}_{1},\dots,p^{\circ}_{n})$.*

### 4.5 Putting all phases together

Combining the transformations described in the four phases (Lemmas 4.3 and Lemma 4.17), we obtain the following structural result.

###### Theorem 4.23.

*Let $\varepsilon\leq 1/13$. Consider an input where jobs come from $n$ distinct types with size parameters $p_{1}>\dots>p_{n}$ and $p_{j+1}\leq\varepsilon^{2}p_{j}$ for all $j\in\{1,\dots,n-1\}$. For any non-anticipatory and non-idling policy $\Pi$ there exists a corresponding non-anticipatory stratified policy $\Pi^{\prime}$ such that for each realization on which the policies produce respective schedules $\mbox{\({\mathcal{S}}\)},\mbox{\({\mathcal{S}}\)}^{\prime}$, for each job $J$, we have*

$$
S_{J}^{\prime}\leq(1+(2n+4)(1+\varepsilon)\varepsilon)(1+5\varepsilon)S_{J}=(1+O(\varepsilon))S_{J}\,.
$$

## 5 Grouping Types with Comparable Sizes

Now, we argue how to get rid of assumption (2) which separates the size parameters of the different job types. Given an arbitrary instance with constantly many size parameters $p_{1}>\dots>p_{n}$, we define “size groups” $G_{1},\dots,G_{\gamma}$ as follows. The largest size group $G_{1}$ contains types with large sizes, namely the largest type $p_{1}$, and recursively all types of size $p_{\ell}$, for $\ell\in\{2,3,\dots\}$, as long as $p_{\ell}>{\varepsilon^{2}}p_{\ell-1}$. Suppose this process ends with putting type $p_{k}$ into $G_{1}$, so that $p_{k+1}\leq{\varepsilon^{2}}p_{k}$. Then we put type $p_{k+1}$ into the next largest size group $G_{2}$, and again fill $G_{2}$ recursively in the same fashion. This results in $\gamma\leq n$ many size groups $G_{1},\dots,G_{\gamma}$, so that the size parameters of any two jobs in consecutive groups are separated by a factor at least $\varepsilon^{-2}$. Note that $n=|G_{1}|+\dots+|G_{\gamma}|$. Also note that the size parameters of all types within a group are within a constant factor of each other, since we still assume the total number of different sizes is bounded by a constant. In particular, $\gamma=1$ is possible, in which case the size parameters of all $N$ jobs are within a factor $\varepsilon^{-2(n-1)}$. We will subsequently refer to the fact that the size parameters within groups are within a constant factor of each other, and that they are sufficiently separated across groups, as follows.

$$
\begin{align*}
\text{For any two types}\;j,j^{\prime}\in G_{h}, j<j^{\prime}: &  & p_{j}\leq & \ \varepsilon^{-2(|G_{h}|-1)}p_{j^{\prime}} \tag{3} \\
\text{For any two types}\;j\in G_{h},j^{\prime}\in G_{h^{\prime}}, h<h^{\prime}: &  & p_{j}\geq & \ \varepsilon^{-2}p_{j^{\prime}} \tag{4}
\end{align*}
$$

In the next section, we describe the dynamic program based on job types that are grouped as described above. The idea is that all jobs with types in group $G_{h}$, even though of possibly different sizes, are only allowed to be started at all time points which are feasible for the *smallest* jobs within $G_{h}$. In fact, it is important to realize that each job type $j\in\{1,\dots,n\}$ is still treated separately by the dynamic program. Denote by $p_{G_{h}}$ the smallest of the size parameters of all types in group $G_{h}$, for $h\in\{1,\dots,\gamma\}$. In particular, by (4), we have that $p_{G_{1}}\geq\varepsilon^{-2}p_{G_{2}}\geq\dots\geq\varepsilon^{-2(\gamma-1)}p_{G_{\gamma}}=\varepsilon^{-2(\gamma-1)}p_{n}$. I.e., the separation of sizes that we assumed in (2), holds for the size representatives. In addition to the notation $G_{h}$ for groups, we use $G(j)$ to denote the group that jobs of type $j$ belong to.

Note that, unlike in the $\varepsilon^{2}$-separated case (Lemma 4.1), we cannot assume anymore that all sizes divide the larger sizes without significant loss. Instead, we make the following similar assumptions that are w.l.o.g. at a loss of a $(1+\varepsilon)$ factor in the objective function.

###### Lemma 5.1.

*At an increase in expected cost of a factor at most $(1+\varepsilon)$, one may assume that*

- (i) $p_{G_{h}}$ *divides* $p_{G_{h-1}}$*, for all* $h\in\{2,\dots,\gamma\}$*, and*
- (ii) $\varepsilon p_{G_{h}}$ *divides* $p_{j}$*, for all* $j\in G_{h}$*.*

In order to (re)define stratified policies, we redefine the sets of time points that are feasible for all jobs within a group of jobs $G_{h}$. We construct $Q_{G_{h}}$ for type groups $G_{h}$ similar to how we constructed $Q_{j}$ for types $j$, with the following notes.

- All types within a type group share the same set of time points.
- The threshold point $p_{G_{h}}^{*}$ and the interval lengths between points $l_{k}^{\prime}$ and $l_{k+1}^{\prime}$, as well as the points in $Q_{G_{h}}$ between $l_{k}^{\prime}$ and $l_{k+1}^{\prime}$ are defined based on the size $p_{G_{h}}$. In particular, the points in $Q_{G_{h}}$ between $l_{k}^{\prime}$ and $l_{k+1}^{\prime}$ are spaced $\varepsilon p_{G_{h}}$ apart, where the last interval before $l_{k+1}^{\prime}$ is longer: The length-$\varepsilon p_{G_{h}}$ intervals are only defined as long as their right endpoint is smaller than $l_{k+1}^{\prime}$ minus the largest processing time in $G_{h}$; see also Phase 4 in Appendix C.

This implies that, in the context of the structural theorem, all types in one type group transition from on-par to ahead at the same time point. At that time point, we schedule an interval for each such type to ensure that the policy is sufficiently ahead for all those types. We stop scheduling types from a type group if there exists a type from that group that would cross a time point from the next type group with larger sizes if its processing time is long.

###### Definition 5.2 (Stratified policy for grouped types).

*Given size groups $G_{1},\dots,G_{\gamma}$, point sets $Q_{G_{\gamma}}\supseteq\dots\supseteq Q_{G_{1}}\ni 0$, and *threshold points* $p_{G_{1}}^{\circ}\in Q_{G_{1}},\dots,p_{G_{\gamma}}^{\circ}\in Q_{G_{\gamma}}$, we say policy $\Pi$ is *stratified with respect to $(Q_{G_{1}},\dots,Q_{G_{\gamma}})$ and $(p^{\circ}_{G_{1}},\dots,p^{\circ}_{G_{\gamma}})$* if it satisfies the following properties.*

- (i) *If* $\Pi$ *starts a job* $J$ *of type* $j$ *at time* $t$*, then* $t\in Q_{G(j)}$*.*
- (ii) *If* $\Pi$ *starts a job* $J$ *of type* $j$ *and* $J$ *is long, then* $\Pi$ *starts no job on the same machine between* $C_{J}$*, the completion time of* $J$*, and* $t^{\prime}:=\arg\min_{t\in Q_{G(j)}}\{t\geq\max\{p_{G(j)}^{\circ},C_{J}\}\}$*, the next time point from* $Q_{G(j)}$ *after* $p_{G(j)}^{\circ}$*.*
- (iii) $\Pi$ *starts jobs of the same type in order of index.*

The grouping of job sizes requires to modify some technical claims that we made earlier in the paper, namely whenever these claims were based on the $\varepsilon^{2}$ separation of size parameters, because this separation is now only true for the size parameters of different groups, but not within a group. The correspondingly modified claims and proofs are contained in Appendix C. We also need accordingly adapted time points $Q$ and threshold points $p^{\circ}$, which we give here for later reference.

###### Definition 5.3.

*We let the thresholds be $p_{G_{h}}^{\circ}=f^{2\to 4}(p_{G_{h}}^{*})$ for all $h=1,\dots\gamma$, and*

$$
Q_{G_{1}}^{\prime}=\left\{l_{k}^{\prime}\geq p_{G_{1}}^{\circ}\,\middle|\,k\in\mathbb{N}_{0}\right\}\,.
$$

*For all $h\in\{2,\dots,\gamma-1\}$, let*

$$
\begin{align*}
Q_{G_{h}}^{\prime} & =\left\{l_{k}^{\prime}\in[p_{G_{h}}^{\circ},p_{G_{h-1}}^{\circ})\,\middle|\,k\in\mathbb{N}_{0}\right\} \\
 & \qquad\cup\left\{l_{k}^{\prime}+i\varepsilon p_{G_{h}}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{G_{h-1}}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{G_{h}}<l_{k+1}^{\prime}-p^{\text{max}}_{G_{h}})\right\}\,,
\end{align*}
$$

*and*

$$
\begin{align*}
Q_{G_{\gamma}}^{\prime} & =\{0\}\cup\left\{l_{k}^{\prime}\in[p_{G_{\gamma}}^{\circ},p_{G_{\gamma-1}}^{\circ})\,\middle|\,k\in\mathbb{N}_{0}\right\} \\
 & \qquad\cup\left\{l_{k}^{\prime}+i\varepsilon p_{G_{\gamma}}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{G_{\gamma-1}}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{G_{\gamma}}<l_{k+1}^{\prime}-p^{\text{max}}_{G_{\gamma}})\right\}\,.
\end{align*}
$$

*We again define the sets $Q_{G_{h}}$ recursively. Let*

$$
Q_{G_{h}}=\begin{cases}Q_{G_{h}}^{\prime}&\text{for \(h=\gamma\),}\\
Q_{G_{h}}^{\prime}\cup(Q_{G_{h+1}}\cap[0,p_{G_{h}}^{\circ}))&\text{for \(h\in\{\gamma-1,\dots,1\}\)}\,.\end{cases}
$$

The grouping of types results in the equivalent of Theorem 4.23, but now without the condition that the sizes be $\varepsilon^{2}$ separated.

###### Theorem 5.4.

*Let $\varepsilon\leq 1/13$. Consider an input where jobs come from $n$ distinct types with size parameters $p_{1}>\dots>p_{n}$. For any non-anticipatory and non-idling policy $\Pi$ there exists a corresponding non-anticipatory stratified policy $\Pi^{\prime}$ such that for each realization on which the policies produce respective schedules $\mbox{\({\mathcal{S}}\)},\mbox{\({\mathcal{S}}\)}^{\prime}$, for each job $J$, we have*

$$
S_{J}^{\prime}\leq(1+(2n+4)(1+\varepsilon)\varepsilon)(1+5\varepsilon)S_{J}=(1+O(\varepsilon))S_{J}\,.
$$

## 6 Dynamic Programming Algorithm

We use most of the same notation as in Section 2 for the description of the dynamic programming algorithm (DP). The main difference between what we describe here and the approach described in Section 2 is that the decisions of the DP are organized along what we refer to as “relevant” points in time, which is a subset of $Q$. The decision to be made at such point in time $t$, given the state of the schedule at time $t$, is described using the number of jobs of each type that have not yet been started and a profile $\mathbf{m}$ of all machine loads. In contrast to the simple DP of Section 2, we now let $\mathbf{m}$ be lexicographically ordered, i.e., we do not specify which machine has a particular load. Moreover, while we still call them “machine loads”, this is technically no longer the correct term, as the schedule also includes idle times. Specifically, $m_{1}$ equals the smallest completion time of any machine in the current (partial) schedule, $m_{2}$ equals the second smallest completion, etc. Here the completion time of a machine is the time at which it processed all jobs scheduled on that machine at a decision time $t$ including any scheduled idle time. In particular, if idle time is scheduled after the completion of the last job, this is included as well. Of note is that the completion time of each machine is non-anticipatorily known at time $t$, since at that time all jobs scheduled on the machine have been started, and potential idle time after the completion of the last job is known through the definition of stratified policies (Definition 4.22. Regardless, for simplicity we refer to vector $\mathbf{m}$ as *machine load profile*.

Given a vector of machine loads $\mathbf{m}$, denote by

$$
t^{*}:=t^{*}(\mathbf{m}):=\min_{\ell}m_{\ell}=m_{1}
$$

the earliest point in time that a machine is available to start processing a job. Unlike in Section 2, we now denote by ${\boldsymbol{\nu}}$ the vector of leftover jobs per type, i.e., $\nu_{j}$ denotes the number of jobs of type $j$ that not yet have started processing. Now, $\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})$ denotes the minimum expected sum of completion times to schedule unscheduled jobs ${\boldsymbol{\nu}}$, given the current machine loads $\mathbf{m}$.

Recall that jobs $J,J^{\prime}$ of the same type $j$ can have probabilities $q_{J}\neq q_{J^{\prime}}$. In view of this and Lemma 2.2, denote by $q_{j}(\nu_{j})$ the smallest probability $q_{J}$ among the $\nu_{j}$ unscheduled jobs of type $j$.

To decrease the size of the dynamic program DP to polynomial size, we redefine the basic DP from Section 2 to only construct stratified policies following Definition 5.2. This restricts which job types can start at any particular time $t^{*}$ (if any). We argue that this reduces the number of machine load profiles that need to be considered to polynomially many.

The DP only starts type-$j$ jobs at times $t\in Q_{G(j)}$. We denote by

$$
\mathcal{J}(t):=\left\{j\in\{1,\dots,n\}\;\middle|\;t\in Q_{G(j)}\right\}
$$

the set of job types for which time $t$ is an allowed start time.

The output of the DP is $\textup{cost}({\boldsymbol{0}},\mathbf{N})$. Computing that value requires recursively computing values $\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})$ that are necessary for this. Finding the necessary values can be done, e.g., by a simple breath-first or depth-first search of the decision tree. We refer to these the parameters that correspond to one of these necessary DP cells as *relevant* parameter values. We implicitly let $\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})=\infty$ for all non-relevant values of $\mathbf{m},{\boldsymbol{\nu}}$, or, in fact, just ignore them. The base case is $\textup{cost}(\mathbf{m},{\boldsymbol{0}})=0$, for any $\mathbf{m}$. The recursion for the dynamic program is as follows.

$$
\textup{cost}(\mathbf{m},{\boldsymbol{\nu}})=\begin{cases}\textup{cost}(\mathbf{m}^{0},{\boldsymbol{\nu}})&\text{if \(\nu_{j}=0\) for all \({j\in\mathcal{J}(t^{*})}\),}\\
\begin{aligned} \min_{j\in\mathcal{J}(t^{*})}\Bigg[q_{j}(\nu_{j})\biggl(\textup{cost}(\mathbf{m}^{j},{\boldsymbol{\nu}}-\mathbf{e}_{j})+(t^{*}+p_{j})\biggr)\\
{}+(1-q_{j}(\nu_{j}))\biggl(\textup{cost}(\mathbf{m},{\boldsymbol{\nu}}-\mathbf{e}_{j})+t^{*}\biggr)\Bigg]\end{aligned}&\text{otherwise.}\end{cases} \tag{5}
$$

Here, $\mathbf{m}^{0}$ is the updated machine-load profile when no job is started at time $t^{*}$. This happens when none of the available job types can be started at time $t^{*}$ without violating the conditions of a stratified policy, i.e., when all jobs of types in $\mathcal{J}(t^{*})$ have already been scheduled. In that case, the machine load profile is updated to $\mathbf{m}^{0}$ by inserting additional idle time on the least loaded machine(s), as explained below in Definition 6.2. In case a job $J$ of type $j$ is started, the number $\nu_{j}$ of remaining jobs of type $j$ is reduced by $1$, so ${\boldsymbol{\nu}}$ is replaced by ${\boldsymbol{\nu}}-\mathbf{e}_{j}$, where $\mathbf{e}_{j}$ denotes the unit-length vector with $j$-th coordinate equal to $1$. If the started job of type $j$ has non-zero processing time, $\mathbf{m}^{j}$ is the updated machine load profile (see Definition 6.2) and $(t^{*}+p_{j})$ the completion time. This happens with probability $q_{j}(\nu_{j})$. If the started job has processing time zero, the completion time is $t^{*}$ and the machine load profile is left unchanged. This happens with probability $1-q_{j}(\nu_{j})$.

First, for an *optimal* stratified policy with respect to $(Q_{G_{1}},\dots,Q_{G_{\gamma}})$ and $(p^{\circ}_{G_{1}},\dots,p^{\circ}_{G_{\gamma}})$, we prove that it does not start a job at time $t^{*}$ if and only if $\nu_{j}=0$ for all ${j\in\mathcal{J}(t^{*})}$ or all machines are busy. Then, we discuss how $\mathbf{m}^{j}$ and $\mathbf{m}^{0}$ are derived from $\mathbf{m}$. What remains then, is to bound the total computation time.

The following lemma is the equivalent of Lemma 2.1 for optimal stratified policies.

###### Lemma 6.1.

*At any time $t\in Q$, any optimal stratified policy $\Pi^{\prime}$ with respect to $(Q_{G_{1}},\dots,Q_{G_{\gamma}})$ and $(p^{\circ}_{G_{1}},\dots,p^{\circ}_{G_{\gamma}})$, starts a job of a type in $\mathcal{J}(t)$ until all machines are busy or no jobs of any type in $\mathcal{J}(t)$ are left.*

###### Definition 6.2 ($\mathbf{m}^{j}$ and $\mathbf{m}^{0}$).

*Machine-load profile $\mathbf{m}^{j}$ is the updated machine load profile when the started job of type $j$ has non-zero size, and $\mathbf{m}^{j}$ is constructed by replacing $\mathbf{m}_{1}$ with $\mathbf{m}_{1}+p_{j}$. Then, to comply with Definition 4.2, rounding up to the next smallest time point $t\geq\mathbf{m}_{1}+p_{j}$, $t\in Q_{G(j)}$, and finally reordering the resulting machine load vector lexicographically.*

*Machine load profile $\mathbf{m}^{0}$ is the updated machine load profile when no job is started. Let $j^{*}=\max\left\{j\;\middle|\;\nu_{j}>0\right\}$ be the index of the smallest size of the remaining job types, and denote by $t(j^{*})=\min\left\{t\in Q_{G(j^{*})}\;\middle|\;t\geq t^{*}(\mathbf{m})\right\}$ the next time point when a job can be started. Note $t(j^{*})>t^{*}(\mathbf{m})$. We construct $\mathbf{m}^{0}$ by setting $\mathbf{m}^{0}_{i}=t(j^{*})$ for all machines $i$ such that $\mathbf{m}_{i}<t(j^{*})$ and $\mathbf{m}^{0}_{i}=\mathbf{m}_{i}$ otherwise (no reordering is necessary).*

###### Definition 6.3 (Relevant parameter values).

*We say that a combination of values $(\mathbf{m},{\boldsymbol{\nu}})$ is *relevant* if that combination of values is necessary to recursively compute $\textup{cost}({\boldsymbol{0}},\mathbf{N})$. Additionally, we say that a time point $t$ is relevant if $t=t^{*}(\mathbf{m})$ for some relevant $(\mathbf{m},{\boldsymbol{\nu}})$.*

It may seem that the definition of relevant time point depends on the relevant machine loads. However, both are in fact governed by the recursion that computes $\textup{cost}({\boldsymbol{0}},\mathbf{N})$. To bound the overall computation time, we divide the proof into three lemmas. First the number of vectors of leftover jobs is easily bounded. Then we bound the number of relevant time points $t^{*}$. Finally, we bound the number of relevant machine load profiles $\mathbf{m}$ with $t^{*}=t^{*}(\mathbf{m})$. Combining these three lemmas, gives us the desired bound on the total number of relevant values $(\mathbf{m},{\boldsymbol{\nu}})$.

###### Lemma 6.4.

*There are $\textup{O}(\,N^{n}\,)$ vectors of leftover jobs per type, ${\boldsymbol{\nu}}$.*

Note that it is generally not true that the number of *all* time points in $Q$ can be polynomially bounded. Therefore, we bound the number of *relevant* time points in $Q$.

###### Lemma 6.5.

*There are at most $N^{n}\varepsilon^{-2n}$ relevant time points in $Q$.*

We next argue about the total number of relevant machine load profiles $\mathbf{m}$, and count them by their corresponding (relevant) time points $t^{*}=t^{*}(\mathbf{m})$. For convenience in what follows, let us define a parameter for the group sizes.

###### Definition 6.6.

*Let $z:=\max_{\ell\in\{1,\dots,\gamma\}}|G_{\ell}|$ be the maximum size of any of the groups.*

Note that $z\leq n$ is a constant, and we have $z=1$ for the case that the job sizes are separated as in (2).

###### Lemma 6.7.

*For each relevant time point $t^{*}$ in $Q$ there are $\textup{O}\left(m^{n\varepsilon^{-2z}}\right)$ relevant machine load profiles $\mathbf{m}$ so that $t^{*}=t^{*}(\mathbf{m})$.*

Bringing Lemma 6.4, Lemma 6.5 and Lemma 6.7 together, we conclude that the number of different parameter values of the dynamic program that need to be computed to calculate $\textup{cost}({\boldsymbol{0}},\mathbf{N})$ is bounded by a polynomial in $N$ and $m$, if $n\in\mbox{\(\textup{O}(\,1\,)\)}$, since $z\leq n$.

###### Lemma 6.8.

*The number of parameter values $(\mathbf{m},{\boldsymbol{\nu}})$ in the dynamic program that need to be computed to recursively calculate $\textup{cost}({\boldsymbol{0}},\mathbf{N})$ is bounded by $\textup{O}\left(N^{2n}\varepsilon^{-2n}m^{n\varepsilon^{-2z}}\right)$.*

We conclude with the main theorem of this section.

###### Theorem 6.9.

*An optimal stratified scheduling policy according to Definition 5.2, and with the time points $Q_{G_{1}}$, …, $Q_{G_{\gamma}}$ and thresholds $p_{G_{1}}^{\circ}$, …, $p_{G_{\gamma}}^{\circ}$ as in Definition 5.3, can be computed in polynomial time, given that the number $n$ of different size parameters $p_{j}$ is constant.*

We conclude with a proof of the main theorem of this paper. See 1.1

###### Proof.

By Theorem 5.4, for any $\varepsilon^{*}>0$, there exists a stratified scheduling policy with performance guarantee $(1+\varepsilon^{*})$. Theorem 6.9 shows that an optimal stratified scheduling policy can be computed in polynomial time, when the number $n$ of different size parameters $p_{j}$ is constant. ∎

## 7 Unbounding the Number of Size Parameters

Here we argue how the PTAS for a constant number of job types can be used to obtain a $\textup{O}(\,\log N\,)$-approximation algorithm that runs in quasi-polynomial time for the problem without a bound on the number of job types.

So consider an arbitrary instance for stochastic scheduling with Bernoulli jobs without restrictions on the number of different job types. As a first first step, following [[5](#ref-5)], one can reduce this problem to a problem with only $\textup{O}(\,\log N\,)$ many types with corresponding sizes that are all powers of some constant $c\geq 2$, by simply rounding size parameters up to the next largest $c^{k}$, for integer $k\geq 1$, while losing only a constant factor in the approximation guarantee. We refer to Lemma A.1 in the appendix. Second, we argue how to obtain a $\textup{O}(\,\log N\,)$-approximation algorithm for the case with $n=\mbox{\(\textup{O}(\,\log N\,)\)}$ many types which are all powers of $c$. To that end, first observe that choosing $\varepsilon=1/13$ in (2) is a feasible choice for all earlier proofs and technical lemmas. That fixed, we can choose the appropriate constant $c=13^{2}$, so that any two distinct size parameters $p_{j}\neq p_{k}$ are separated by a factor $\geq 1/\varepsilon^{2}$, because all job sizes are powers of $c$. Consequently we have that assumption (2) holds because all sizes are powers of $c$. Hence there is no need for grouping types of comparable sizes as in Section 5, respectively, the $\textup{O}(\,\log N\,)$ many type groups $G_{i}$ contain only one type each, so $|G_{i}|=1$, and $z=1$ in Definition 6.6. Given that $\varepsilon=1/13$ is a constant, all this implies that Lemma 6.8 limits the number of parameter values for the dynamic program to $\textup{O}(\,(Nm/\varepsilon)^{\mbox{\(\textup{O}(\,\log N\,)\)}}\,)$, hence Theorem 6.9 implies that we can compute an optimal stratified scheduling policy in quasi-polynomial time, given that there are $\textup{O}(\,\log N\,)$ many types with size parameters that are powers of $c$.

As to the performance guarantee for the stratified scheduling policy per Theorem 4.23, recall that it is $1+\mbox{\(\textup{O}(\,n\varepsilon\,)\)}=\mbox{\(\textup{O}(\,\log N\,)\)}$, which is the guarantee that we now have for any instance with $\textup{O}(\,\log N\,)$ many types with size parameters that are powers of $c$. Finally using Lemma A.1 with $c=13^{2}$, we obtain the existence of a policy that can be computed in quasi-polynomial time for an instance without any restriction on the number of size parameters, and with performance guarantee $13^{4}+13^{2}\cdot\mbox{\(\textup{O}(\,\log N\,)\)}=\mbox{\(\textup{O}(\,\log N\,)\)}$. This proves our second main theorem, which we repeat here.

See 1.2

## 8 Conclusion

Even though the conceptual idea underlying our results is simple, the technical details to work them out for the most general case are not. Indeed, the major complications show up when moving from two job types to a larger number of job types. This happens because of the interplay of three issues, namely (i) the allowed time points for job types being nested in a nontrivial way, (ii) the necessity to schedule “enough volume” in the corresponding intervals per job type, and (iii) the necessity to keep the modified optimal policy non-anticipatory. Although simplifications are certainly achievable, we currently do not see how to move to an unbounded number of job types without losing a $\textup{O}(\,\log N\,)$ factor. That still leaves open the (im)possibility of constant factor approximations for the problem. Yet, our work has significantly reduced the complexity gap for stochastic parallel machine scheduling.

#### Acknowledgements.

The authors would like to thank Schloss Dagstuhl and the organizers of the 2025 workshop on “Scheduling & Fairness”, as well as the subsequent Dagstuhl workshop on “Approximation Algorithms for Stochastic Optimization”, which helped finishing some of the final bits for this work.

#### Disclaimer.

No polylog($N$) factors have been oppressed during this work.

## References

- [1] S. Balseiro, D. Brown, and C. Chen. Static routing in stochastic scheduling: Performance guarantees and asymptotic optimality. Operations Research, 66:1641–1660, 2018.
- [2] J. Bruno, E. Coffman Jr., and R. Sethi. Scheduling independent tasks to reduce mean finishing time. Communications of the ACM, 17(7):382–387, 1974.
- [3] J. Bruno, P. J. Downey, and G. Frederickson. Sequencing tasks with exponential service times to minimize the expected flowtime or makespan. Journal of the ACM, 28:100–113, 1981.
- [4] F. Eberle, F. Fischer, J. Matuschke, and N. Megow. On index policies for stochastic minsum scheduling. Operations Research Letters, 47:213–218, 2019.
- [5] A. Gupta, B. Moseley, and R. Zhou. Minimizing completion times for stochastic jobs via batched free times. In ACM-SIAM Symposium on Discrete Algorithms (SODA), pages 1905–1930. ACM, 2023.
- [6] V. Gupta, B. Moseley, M. Uetz, and Q. Xie. Greed works—online algorithms for unrelated machine stochastic scheduling. Mathematics of Operations Research, 45(2):497–516, 2020.
- [7] V. Gupta, B. Moseley, M. Uetz, and Q. Xie. Corrigendum: Greed works—online algorithms for unrelated machine stochastic scheduling. Mathematics of Operations Research, 46(3):1230–1234, 2021.
- [8] S. Im, B. Moseley, and K. Pruhs. Stochastic Scheduling of Heavy-tailed Jobs. In Symposium on Theoretical Aspects of Computer Science (STACS), pages 474–486, 2015.
- [9] S. Jäger. Approximation in deterministic and stochastic machine scheduling. PhD thesis, TU Berlin, 2021.
- [10] S. Jäger. An improved greedy algorithm for stochastic online scheduling on unrelated machines. Discrete Optimization, 47:100753, 2023.
- [11] N. Megow, M. Uetz, and T. Vredeveld. Models and algorithms for stochastic online scheduling. Mathematics of Operations Research, 31(3):513–525, 2006.
- [12] R. H. Möhring, F. J. Radermacher, and G. Weiss. Stochastic scheduling problems I: General strategies. ZOR - Zeitschrift für Operations Research, 28:193–260, 1984.
- [13] R. H. Möhring, F. J. Radermacher, and G. Weiss. Stochastic scheduling problems II: Set strategies. ZOR - Zeitschrift für Operations Research, 29:65–104, 1985.
- [14] R. H. Möhring, A. S. Schulz, and M. Uetz. Approximation in stochastic scheduling: The power of LP-based priority policies. Journal of the ACM, 46:924–942, 1999.
- [15] C. Papadimitriou. Computational Complexity. Pearson, 1993.
- [16] M. Pinedo. Scheduling: Theory, Algorithms, and Systems. Springer, 5th edition, 2016.
- [17] Y. Raaijmakers, S. Borst, and O. Boxma. Redundancy scheduling with scaled bernoulli service requirements. Queueing Systems, 93:67–82, 2019.
- [18] A. S. Schulz. Stochastic online scheduling revisited. In International Conference on Combinatorial Optimization and Applications (COCOA), pages 448–457. Springer Berlin Heidelberg, 2008.
- [19] M. Skutella, M. Sviridenko, and M. Uetz. Stochastic scheduling on unrelated machines. Mathematics of Operations Research, 41(3):851–864, 2016.
- [20] M. Skutella and M. Uetz. Stochastic machine scheduling with precedence constraints. SIAM Journal on Computing, 34:788–802, 2005.
- [21] L. Tao, L. Chen, and G. Zhang. Scheduling stochastic jobs - complexity and approximation algorithms. In S. Biundo, M. Do, R. Goldman, M. Katz, Q. Yang, and H. H. Zhuo, editors, Proceedings of the International Conference on Automated Planning and Scheduling, ICAPS 2021, pages 367–375. AAAI, 2021.
- [22] M. Uetz. When greediness fails: Examples from stochastic scheduling. Operations Research Letters, 31:413–419, 2003.
- [23] R. Weber, P. Varaiya, and J. Walrand. Scheduling jobs with stochastically ordered processing times on parallel machines to minimize expected flowtime. Journal of Applied Probability, 23:841–847, 1986.
- [24] G. Weiss and M. Pinedo. Scheduling tasks with exponential service times on non-identical processors to minimize various cost functions. Journal of Applied Probability, 17:187–202, 1980.

## Appendix

## Appendix A From $\textup{O}(\,\log N\,)$ Many Types to Arbitrarily Many Types

Here we argue, analogous to [[5](#ref-5)], that we can reduce the general problem without any restrictions on the size parameters, to the problem where we have only $\textup{O}(\,\log N\,)$ many size parameters, all powers of some constant $c\geq 2$, at the expense of losing only a constant factor in the performance guarantee.

###### Lemma A.1 (Cp. Lemma 3.3 in [[5](#ref-5)]).

*Suppose we can compute, in (quasi-)polynomial time, a policy $\Pi$ for scheduling $N$ Bernoulli jobs with $n=\mbox{\(\textup{O}(\,\log N\,)\)}$ different size parameters, all powers of some $c\geq 2$, and with performance guarantee $\alpha\geq 1$. Then we can compute, in (quasi-)polynomial time, a policy for scheduling $N$ Bernoulli jobs without any restrictions on the size parameters and with performance guarantee $(c^{2}+c\alpha)$.*

The proof follows exactly the same lines as that of [[5](#ref-5), Appendix C]; it is given here for the sake of completeness, and with only small adaptations.

###### Proof.

Given $N$ Bernoulli jobs[^4] without restrictions on the number of size parameters, round all $p_{J}$ to the next largest power of $c$, say $p_{J}^{\prime}$. Any policy for the original instance with sizes $p_{J}$ can be translated into a feasible policy for an instance with sizes $cp_{J}$, with expected cost at most $c$ times higher. It follows that the optimal policy $\Pi^{\prime}$ for the instance with rounded sizes $p_{J}^{\prime}\leq cp_{J}$ has expected cost at most $c$ times the expected cost of the optimal policy for the original instance. Now $\Pi^{\prime}$ yields a feasible policy also for the original instance (by leaving machines idle), with expected cost at most $c$ times the expected cost of the optimal policy. So losing at most a factor $c$, we may assume from now on that all $p_{J}$ are powers of $c\geq 2$.

[^4]: Recall that, with a slight abuse of notation, $N$ denotes the number of jobs as well as the set of all jobs.

Next, for simplicity, for the given job set $N$ assume w.l.o.g. that all $p_{J}$ are scaled uniformly so that the expected cost of an optimal policy $\Pi^{*}(N)$ for the instance with rounded size parameters equals $\textup{OPT}:=\sum_{J\in N}\mbox{\({\mathbb{E}}[\,C^{\Pi^{*}(N)}_{J}\,]\)}=1$. Note that this also implies that $\mbox{\({\mathbb{E}}[\,X_{J}\,]\)}\leq 1$ for all jobs $J$.

Now partition the set of jobs $N$ into three classes $S\cup M\cup L$ so that $S$ are the small jobs with $p_{J}<\frac{1}{N^{2}}$, $M$ are the medium jobs with $\frac{1}{N^{2}}\leq p_{J}<N^{8}$, and $L$ are the large jobs with $p_{J}\geq N^{8}$. Note that, due to the rounding to powers of $c\geq 2$, $M$ can only contain jobs with $\textup{O}(\,\log N\,)$ different size parameters $p_{J}$. The idea, somewhat standard in scheduling, is that only jobs $M$ really matter.

We claim that the following policy $\Pi^{\prime}$ has expected cost at most $2+\alpha$: First, greedily schedule the jobs in $L$ in arbitrary order. If any of these jobs turns out long, greedily schedule all remaining jobs, again in arbitrary order. Otherwise, all $L$-jobs have $X_{J}=0$, then continue scheduling jobs in $S$ greedily, in arbitrary order. Note that, due to their small size, they all finish by time ${1}/{N}$. Then schedule jobs $M$ from time ${1}/{N}$ on, using given policy $\Pi$ for job set $M$.

To see that the claim on the expected performance is true, distinguish the two cases that (i) all $L$-jobs have $X_{j}=0$ and (ii) that at least some $L$-job turns out long.

- (i) Conditioned on all $L$-jobs having size $X_{J}=0$, the expected cost of $\Pi^{\prime}$ is at most

  $$
  \sum_{J\in N}\mbox{\({\mathbb{E}}[\,C_{J}^{\Pi^{\prime}}\,]\)}\leq N\cdot\frac{1}{N}+N\cdot\frac{1}{N}+\sum_{J\in M}\mbox{\({\mathbb{E}}[\,C_{J}^{\Pi(M)}\,]\)}\leq 2+\alpha\sum_{J\in M}\mbox{\({\mathbb{E}}[\,C_{J}^{\Pi^{*}(M)}\,]\)}\leq 2+\alpha=(2+\alpha)\,\textup{OPT}\,.
  $$

  Here, the first inequality follows by definition of policy $\Pi^{\prime}$. The second inequality is the performance guarantee for the given policy $\Pi$. The third inequality is true because $\Pi^{*}(M)$ is defined to be an optimal policy to schedule jobs $M$, but since $M\subseteq N$, we have $\sum_{J\in M}\mbox{\({\mathbb{E}}[\,C^{\Pi^{*}(M)}_{J}\,]\)}$ $\leq$ $\sum_{J\in M}\mbox{\({\mathbb{E}}[\,C^{\Pi^{*}(N)}_{J}\,]\)}$ $\leq$ $\sum_{J\in N}\mbox{\({\mathbb{E}}[\,C^{\Pi^{*}(N)}_{J}\,]\)}=1$. Here, note that indeed, $\Pi^{*}(N)$ is a well defined policy for job set $M$: when scheduling $N$, all jobs $S\cup L$ could have processing time $X_{J}=0$.
- (ii) Conditioned on some $L$-job turning out long, observe that policy $\Pi^{\prime}$ is just some greedy list scheduling algorithm; this is the same as in [[5](#ref-5)]: In a nutshell, either only one job turns out long and all other jobs at least a factor $N^{2}$ shorter, in which case none of the other jobs finishes later than the long job, leading to a (conditional) bound $2\textup{OPT}$. If this is not the case, one conditions on the lengths of the longest and second longest jobs. But taking into account that by scaling we have $\mbox{\({\mathbb{E}}[\,X_{J}\,]\)}\leq 1$, and by independence of the $X_{J}$, the probability of having two long jobs is very small by Markov’s inequality, which outweighs the cost of the resulting schedule. Exactly as in the proof of [[5](#ref-5), Appendix C], one can therefore show that also for this case, one gets the (conditional) bound

  $$
  \sum_{J\in N}\mbox{\({\mathbb{E}}[\,C_{J}^{\Pi^{\prime}}\,]\)}\leq c\,\textup{OPT}\,.
  $$

  We do not repeat the details of these arguments here; we only note that with a little care one readily sees that the arguments given in [[5](#ref-5), Appendix C] lead to the bound $c\,\textup{OPT}$.

In summary, for both cases the policy $\Pi^{\prime}$ has expected cost no more than $(c+\alpha)\textup{OPT}$ (as $c\geq 2)$. Since OPT was defined to be the cost of the optimal solution after the rounding, and the rounding incurs an additional factor $c$, we arrive at the claimed performance guarantee $(c^{2}+c\alpha)$. ∎

## Appendix B Omitted Proofs

See 2.1

###### Proof.

The proof is by contradiction. Consider a state at time $t$ where optimal policy $\Pi^{*}$ decides to leave machine $i$ idle, say for a period $[t,t^{\prime\prime})$, while there are jobs yet unscheduled at $t$. (Also $t^{\prime\prime}=\infty$ is possible.) Now consider the first job, say job $J$, that policy $\Pi^{*}$ starts on any machine *after* time $t$, say at time $t^{\prime}>t$ on machine $i^{\prime}$. (Also $i^{\prime}=i$ is possible.) Note that $\Pi^{*}$’s decision to schedule $J$ at time $t^{\prime}$ on machine $i^{\prime}$ depends only on information that was already available at time $t$, because no other job was started in period $[t,t^{\prime})$, and the processing times of all busy jobs at time $t$ are known, since they all follow a Bernoulli distribution. We therefore can redefine $\Pi^{*}$ for the state at time $t$ by scheduling job $J$ on machine $i$, instead of leaving machine $i$ idle. Job $J$ now finishes $t^{\prime}-t>0$ time units earlier than before. When $X_{J}=0$, we can simulate $\Pi^{*}$ after finishing $j$, by introducing the same amount of idle time on machine $i$ as the original $\Pi^{*}$ did. When $X_{J}=p_{J}>0$, we can switch roles of machines $i$ and $i^{\prime}$, meaning that machine $i^{\prime}$ takes the jobs that were originally planned on machine $i$ after the idle time, and machine $i$ schedules the jobs that were originally scheduled on machine $i^{\prime}$ after completion of job $j$. Since $t<t^{\prime}\leq t^{\prime\prime}$, this is indeed possible by leaving machine $i^{\prime}$ idle in $[t^{\prime},t^{\prime\prime})$, and by introducing another idle time of length $t^{\prime}-t$ after finishing job $J$ on machine $i$. That yields that all jobs except $J$ are finishing at the same time as in $\Pi^{*}$. This modification improves policy $\Pi^{*}$’s expected objective value by an amount $t^{\prime}-t>0$, contradicting optimality. ∎

See 3.2

###### Proof.

We claim that, for any pair of jobs $J,J^{\prime}$, if $S_{J}\leq S_{J^{\prime}}$ then $S_{J^{\prime}}^{1}-S_{J}^{1}\geq S_{J^{\prime}}-S_{J}$. Hence stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$ is feasible because ${\mathcal{S}}$ is. Moreover, it follows that $\Pi^{1}$ with $\mbox{\({\mathcal{S}}\)}(\Pi^{1})=\mbox{\({\mathcal{S}}\)}^{1}$ can be defined by simulating $\Pi$ because the claim in particular implies that the order of start times remains unaffected.

To show the claim, distinguish two cases:

- $S_{J}<p_{1}$: Then $S_{J}^{1}=S_{J}$ and $S_{J^{\prime}}^{1}\geq S_{J^{\prime}}$ and the statement trivially follows.
- $S_{J},S_{J^{\prime}}\geq p_{1}$: Then $S_{J^{\prime}}^{1}-S_{J}^{1}=S_{J^{\prime}}-S_{J}+3(1+\varepsilon)\varepsilon p_{1}-3(1+\varepsilon)\varepsilon p_{1}=S_{J^{\prime}}-S_{J}$.

It remains to argue about the increase in start time. Consider an arbitrary job $J$. If $S_{J}<p_{1}$, then $S_{J}^{1}=S_{J}<(1+\varepsilon_{1})S_{J}$ for any $\varepsilon_{1}\geq 0$. Otherwise,

$$
S_{J}^{1}=S_{J}+3(1+\varepsilon)\varepsilon p_{1}\leq(1+3(1+\varepsilon)\varepsilon)S_{J},
$$

using that $S_{J}\geq p_{j}$, and the statement holds for $\varepsilon_{1}=3(1+\varepsilon)\varepsilon\in\mbox{\(\textup{O}(\,\varepsilon\,)\)}$. ∎

See 3.3

###### Proof.

First note that no two jobs are processed during the same time on the same machine: This follows directly from Lemma 3.2, the fact that the non-intersecting type-$2$ spaces are inserted in the formerly idle interval $[C_{i}^{+},S_{i}^{+})$, and the fact that, at any time $t\geq S_{i}^{+}$ at which $\mbox{\({\mathcal{S}}\)}^{2}$ starts some type-$2$ job, $\mbox{\({\mathcal{S}}\)}^{1}$ starts a *long* type-$2$ job. Finally note that all the jobs are scheduled because the total volume of type-$2$ spaces created is larger than the total volume of type-2 jobs, for each realization of $X_{J}$’s. ∎

See 3.4

###### Proof.

Fix any machine $i$, and focus on that machine. Part (i) directly follows because $\mbox{\({\mathcal{S}}\)}^{1}$ and $\mbox{\({\mathcal{S}}\)}^{2}$ schedule type-$1$ jobs identically. Part (ii) holds because by time $S_{i}^{+}$ the schedule $\mbox{\({\mathcal{S}}\)}^{2}$, if it has not started all type-$2$ jobs and compared to $\mbox{\({\mathcal{S}}\)}^{1}$, has processed an additional amount of type-$2$ volume of exactly

$$
p_{2}\Big(\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor+1\Big)>\varepsilon p_{1}
$$

on machine $i$, and, for any $t\geq S_{i}^{+}$ at which $\mbox{\({\mathcal{S}}\)}^{1}$ schedules a type-2 job on machine $i$, $\mbox{\({\mathcal{S}}\)}^{2}$ also schedules a type-2 job on machine $i$, unless it has started all type-2 jobs already. Finally, for Part (iii) notice that $(\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor+1)p_{2}=\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor p_{2}+p_{2}\leq\varepsilon p_{1}+\varepsilon^{2}p_{1}=(1+\varepsilon)\varepsilon p_{1}$. So by construction of $\mbox{\({\mathcal{S}}\)}^{2}$, no job is started on machine $i$ at or after $C_{i}^{+}+(1+\varepsilon)\varepsilon p_{1}+(\lfloor\frac{\varepsilon p_{1}}{p_{2}}\rfloor+1)p_{2}\leq C_{i}^{+}+2(1+\varepsilon)\varepsilon p_{1}$ and before $S_{i}^{+}$. ∎

See 3.5

###### Proof.

The interval $I_{k}$ has length at most $|I_{k}|\leq\varepsilon p_{1}$. Note that at most one job that starts within $I_{k}$ can extend beyond the right endpoint of $I_{k}$. If this is an type-2 job, its processing time is at most $\varepsilon^{2}p_{1}<\varepsilon p_{1}$, so the total volume of type-2 jobs that start on machine $i$ in $I_{k}$ is strictly less than $(1+\varepsilon)\varepsilon p_{1}$. If it is a type-1 job (note that any long type-1 job that starts in $I_{k}$ is such a job), the total volume of type-2 jobs that start on $i$ in $I_{k}$ is strictly less than $\varepsilon p_{1}$. ∎

See 3.6

###### Proof.

Consider jobs $J,J^{\prime}$ with $S_{J}^{2}\leq S_{J^{\prime}}^{2}$. We argue that $S_{J^{\prime}}^{3}-S_{J}^{3}\geq S_{J^{\prime}}^{2}-S_{J}^{2}$, which implies feasibility using feasibility of $\mbox{\({\mathcal{S}}\)}^{2}$. Indeed, let $S_{J}^{2}\in I_{k}$ and $S_{J^{\prime}}^{2}\in I_{\ell}$. If $k=\ell$, then the statement follows directly since both jobs got delayed by the same amount. If, on the other hand $k<\ell$, then $S_{J}^{2}=l_{k}+x$ for some $x\geq 0$ and $S_{J^{\prime}}^{2}=l_{\ell}+y$ for some $y\geq 0$. Hence, $S_{J^{\prime}}^{3}-S_{J}^{3}=(1+5\varepsilon)(l_{\ell}-l_{k})+x-y\geq l_{\ell}-l_{k}+x-y=S_{J^{\prime}}^{2}-S_{J}^{2}$. ∎

See 3.7

###### Proof.

By construction, if $S^{2}_{J}\in I_{b}$ for some index $b$, then $S^{3}_{J}\in I_{b}^{\prime}$, and furthermore, if $S^{2}_{J}=l_{b}+x$ for $x<\varepsilon p_{1}$, then $S^{3}_{J}=l_{b}^{\prime}+x$. We have $C^{2}_{J}=l_{b}+x+p_{1}$ and $C^{3}_{J}=l^{\prime}_{b}+x+p_{1}$. Therefore,

$$
k-b=\left\lceil\frac{x+p_{1}}{\varepsilon p_{1}}\right\rceil,\text{ and }\ell-b=\left\lceil\frac{x+p_{1}}{(1+5\varepsilon)\varepsilon p_{1}}\right\rceil.
$$

To see that $\ell<k-1$, it therefore suffices to show that

$$
\frac{x+p_{1}}{\varepsilon p_{1}}\geq\frac{x+p_{1}}{(1+5\varepsilon)\varepsilon p_{1}}+2,
$$

which can be verified to hold for $\varepsilon\leq{3}/{10}$. The idleness property follows simply by construction and feasibility of $\mbox{\({\mathcal{S}}\)}^{2}$ (Lemma 3.3). ∎

See 3.8

###### Proof.

For parts (i) and (ii), it suffices, by Lemma 3.4 and the fact that $f^{i\to j}$ is the identity for $i,j\in\{1,2\}$, to show that at any time $t$

- the set of jobs started on machine $i$ until time $t$ under $\mbox{\({\mathcal{S}}\)}^{3}$ is exactly the same as that started on $i$ until time $f^{3\rightarrow 2}(t)$ under $\mbox{\({\mathcal{S}}\)}^{2}$, and
- for any job $J$ that has been started on $i$ with $S_{J}^{3}\leq t$, it holds:

  $$
  t-S_{J}^{3}\leq f^{3\rightarrow 2}(t)-S_{J}^{2}.
  $$

The first point directly follows because $f^{3\rightarrow 2}$ is monotone and, for any job $J$,

$$
S_{J}^{2}=f^{3\rightarrow 2}(S_{J}^{3}).
$$

The second point follows directly because $f^{3\rightarrow 2}$ is $1$-Lipschitz.

For part (iii), again by Lemma 3.4, we have that $\mbox{\({\mathcal{S}}\)}^{2}$ is idle on machine $i$ in intervals $[C_{i}^{+},C_{i}^{+}+(1+\varepsilon)\varepsilon p_{1})$ as well as $[C_{i}^{+}+2(1+\varepsilon)\varepsilon p_{1},S_{i}^{+})$. Thus, under $\mbox{\({\mathcal{S}}\)}^{2}$ no job is started in either $I_{k}$ or $I_{\ell-1}$ and the statement carries over also to $\mbox{\({\mathcal{S}}\)}^{3}$ and $I_{k}^{\prime}$, $I_{\ell-1}^{\prime}$ by construction of $\mbox{\({\mathcal{S}}\)}^{3}$. ∎

See 3.10

###### Proof.

By Lemma 3.9, the total volume of type-2 jobs processed by $\mbox{\({\mathcal{S}}\)}^{4}$ in $I_{k}^{\prime}$ on machine $i$ is strictly less than $(1+\varepsilon)\varepsilon p_{1}$. The claim then follows because this volume is processed by $\mbox{\({\mathcal{S}}\)}^{4}$ without leaving idle time and $|I_{k}^{\prime}|\geq(1+\varepsilon)\varepsilon p_{1}$. ∎

See 3.16

###### Proof.

First note that, until time $p_{1}$, the two sets $Q_{2}$ and $Q_{1}$ coincide. So if $t\leq p_{1}$, the lemma holds. If $t>p_{1}$, then $t\in\left\{l_{k}^{\prime}+i\varepsilon p_{2}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{1})\wedge(l_{k}^{\prime}+i\varepsilon p_{2}<l_{k+1}^{\prime}-p_{2})\right\}$ and therefore $t_{1}<t<t_{2}-p_{2}$ for two consecutive timepoints $t_{1},t_{2}\in Q_{1}$, which implies that no $t^{\prime}\in Q_{1}$ exists such that $t<t^{\prime}<t+p_{2}$. ∎

See 3.17

###### Proof.

For type-$1$ jobs, the lemma follows from the fact that $Q_{1}$ contains all $l_{k}^{\prime}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ starts type-$1$ jobs only at such points. For a job $J$ that starts in $I_{0}^{\prime}$, note that its start time $S_{J}^{4}$ is determined by the number of type-$2$ jobs that precede it on the same machine that are long. Since we assume that $\frac{1}{\varepsilon}$ is integer and $S_{J}^{4}$ is just a multiple of $p_{2}$, $S_{J}^{4}$ aligns to $Q_{1}$ and $Q_{2}$. For any type-$2$ job $J$ that starts in $I_{k}^{\prime}$ for some $k\geq 1$, its starting time is again a multiple of $p_{2}$ plus the left endpoint $l_{k}^{\prime}$ of $I_{k}^{\prime}$. Since $\frac{1}{\varepsilon}$ is integer, this aligns to $Q_{2}$. ∎

See 3.18

###### Proof.

We need to show that the three properties in Definition 3.1 are satisfied.

Property (i), follows from Lemma 3.17.

Property (ii), follows from Lemma 3.14 for type-$1$ jobs. For any type-$2$ job $J$, note that by construction it must complete at a $Q_{2}$-timepoint and the property trivially holds.

Finally, property (iii) holds directly by construction: all schedules considered during the transformation satisfy this property by design. ∎

See 4.1

###### Proof.

Assume the divisibility assumption holds for $p_{n}^{\prime},\dots,p_{j}^{\prime}$, then it suffices to round $p_{j-1}$ up to $p_{j-1}^{\prime}$ by at most $p_{j}^{\prime}\leq p_{j}+p_{j+1}^{\prime}\leq\cdots\leq p_{j}+\dots+p_{n}\leq\sum_{k=j}^{n}\varepsilon^{2(k-j+1)}p_{j-1}=\varepsilon^{2}p_{j-1}\sum_{k=0}^{n-j}\varepsilon^{2k}=\varepsilon^{2}p_{j-1}{(1-\varepsilon^{2(n-j+1)})}/{(1-\varepsilon^{2})}\leq\varepsilon^{2}p_{j-1}/{(1-\varepsilon^{2})}\leq\varepsilon p_{j-1}$ for $\varepsilon\leq 0.618$. Then observe that any policy for the original instance with sizes $p_{j}$ can be translated into a feasible policy for an instance with sizes $(1+\varepsilon)p_{j}$, with expected cost at most $(1+\varepsilon)$ times higher. It follows that the optimal policy for the instance with rounded sizes $p_{j}^{\prime}\leq(1+\varepsilon)p_{j}$ has expected cost at most $(1+\varepsilon)$ times the expected cost of the optimal policy for the original instance. This in turn yields a feasible policy for the original instance (by leaving machines idle), with expected cost at most $(1+\varepsilon)$ times the expected cost of the optimal policy. ∎

See 4.3

###### Proof.

We claim that, for any pair of jobs $J,J^{\prime}$, if $S_{J}\leq S_{J^{\prime}}$ then $S_{J^{\prime}}^{1}-S_{J}^{1}\geq S_{J^{\prime}}-S_{J}$. Hence stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$ is feasible because ${\mathcal{S}}$ is. Moreover, it follows that $\Pi^{1}$ with $\mbox{\({\mathcal{S}}\)}(\Pi^{1})=\mbox{\({\mathcal{S}}\)}^{1}$ can be defined by simulating $\Pi$ because the claim in particular implies that the order of start times remains unaffected.

To show the claim, note from the definition that $S^{1}_{J}-S_{J}$ is non-decreasing in $S_{J}$. Therefore, for any pair of jobs $J,J^{\prime}$, if $S_{J^{\prime}}\leq S_{J}$, we have that $S_{J}^{1}-S_{J^{\prime}}^{1}\geq S_{J}-S_{J^{\prime}}$.

It remains to argue about the increase in start time. Consider an arbitrary job $J$. Let $j\in\{1,\dots,n\}$ be such that we have

$$
\begin{align*}
S_{J}^{1} & =S_{J}+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=j}^{n-1}(n-j^{\prime}+3)p_{j^{\prime}}\,. \\
\text{Then, because the types are}\;\varepsilon^{2}\;\text{-separated,} \\
S_{J}^{1} & \leq S_{J}+(1+\varepsilon)\varepsilon\sum_{j^{\prime}=j}^{n-1}(n-j^{\prime}+3)\varepsilon^{2(j^{\prime}-j)}p_{j} \\
 & \leq S_{J}+(n+2)(1+\varepsilon)\varepsilon\sum_{j^{\prime}=0}^{n-1-j}\varepsilon^{2j^{\prime}}p_{j} \\
 & \leq S_{J}+(n+2)(1+\varepsilon)\varepsilon\frac{1-\varepsilon^{2(n-j)}}{1-\varepsilon^{2}}p_{j} \\
 & \leq S_{J}+2(n+2)(1+\varepsilon)\varepsilon p_{j}\ \leq\ (1+2(n+2)(1+\varepsilon)\varepsilon)S_{J}\,.
\end{align*}
$$

The last inequality holds because $p_{j}\leq S_{J}$, and the second-to-last inequality holds for $\varepsilon\leq 1/\sqrt{2}$. ∎

See 4.5

###### Proof.

First note that no two jobs are processed during the same time on the same machine: This follows from Lemma 4.3, the fact that spaces are non-intersecting and are either reserved in the formerly idle intervals or where $\mbox{\({\mathcal{S}}\)}^{1}$ starts a long job of the corresponding type. Finally, note that all jobs are scheduled, because the total volume type-$j$ spaces created is larger than the total type-$j$ volume. ∎

See 4.6

###### Proof.

Fix any machine $i$, and focus on that machine. Parts (i) directly follows because if in $\mbox{\({\mathcal{S}}\)}^{1}$ a long type-$j$ job is started at $t$, then by construction $\mbox{\({\mathcal{S}}\)}^{2}$ either starts exactly the same job (if $j$ is on-par at $t$) or reserve a type-$j$ space starting at $t$ (if $j$ is ahead at $t$).

To prove Part (ii), we consider $t$ such that $\mbox{\({\mathcal{S}}\)}^{2}$ has not started all type-$j$ jobs by time $t$. Note that, during any time interval before $t$, $\mbox{\({\mathcal{S}}\)}^{2}$ processes at least as much type-$j$ volume as $\mbox{\({\mathcal{S}}\)}^{1}$. Additionally, in an interval $[C^{+}_{i}(k),S^{+}_{i}(k))$ before $t$ during which $j$ is an ahead type, $\mbox{\({\mathcal{S}}\)}^{2}$ processes an additional amount of type-$j$ volume of at least

$$
\left\lfloor\frac{\varepsilon p_{k}}{p_{j}}+1\right\rfloor p_{j}>\varepsilon p_{k}
$$

on machine $i$.

For Part (iii) notice that $\lfloor\frac{\varepsilon p_{j}}{p_{k}}+1\rfloor p_{k}\leq(1+\varepsilon)\varepsilon p_{j}$ for all $k\in\{j+1,\dots,n\}$. Hence, by construction of $\mbox{\({\mathcal{S}}\)}^{2}$, no job starts on machine $i$ at or after $C^{+}_{i}(j)+2(1+\varepsilon)\varepsilon p_{j}+(n-j)\lfloor\frac{\varepsilon p_{j}}{p_{k}}+1\rfloor p_{k}\leq C^{+}_{i}(j)+(n-j+2)(1+\varepsilon)\varepsilon p_{j}\leq S^{+}_{i}(j)-(1+\varepsilon)\varepsilon p_{j}$ but before $S^{+}_{i}(j)$.

Finally, for Part (iv), consider the job $J^{\star}$ that has the first completion time at or after $p_{j}$ on machine $i$ in ${\mathcal{S}}$. I.e., job $J^{\star}$ determines $C^{\star}_{i}(j)$. By definition, ${\mathcal{S}}$ starts $J^{\star}$ before $p_{j}$. Therefore, $\mbox{\({\mathcal{S}}\)}^{2}$ starts $J^{\star}$ before $p_{j}^{*}$. Furthermore, ${\mathcal{S}}$ starts the next job on $i$ not before $C^{\star}_{i}(j)$, and therefore, $\mbox{\({\mathcal{S}}\)}^{1}$ does not start the next job before $S^{+}_{i}(j)$. Since $\mbox{\({\mathcal{S}}\)}^{2}$ only fills the idle time between $C^{+}_{i}(j)+2(1+\varepsilon)\varepsilon p_{j}$ and $S^{+}_{i}(j)-(1+\varepsilon)\varepsilon p_{j}$, the statement follows. ∎

See 4.7

###### Proof.

The interval $I_{k}$ has length at most $|I_{k}|\leq\varepsilon p_{j}$. Note that at most one job that starts within $I_{k}$ can extend beyond the right endpoint of $I_{k}$. If this is an ahead job, its processing time is at most $\varepsilon^{2}p_{j}<\varepsilon p_{j}$, so the total volume of ahead jobs that start on machine $i$ in $I_{k}$ is strictly less than $(1+\varepsilon)\varepsilon p_{j}$. If it is an on-par job (note that any long on-par job that starts in $I_{k}$ is such a job), the total volume of ahead jobs that start on $i$ in $I_{k}$ is strictly less than $\varepsilon p_{j}$. ∎

See 4.9

###### Proof.

Consider jobs $J,J^{\prime}$ with $S_{J}^{2}\leq S_{J^{\prime}}^{2}$. We argue that $S_{J^{\prime}}^{3}-S_{J}^{3}\geq S_{J^{\prime}}^{2}-S_{J}^{2}$, which implies feasibility using feasibility of $\mbox{\({\mathcal{S}}\)}^{2}$. Indeed, let $S_{J}^{2}\in I_{k}$ and $S_{J^{\prime}}^{2}\in I_{\ell}$. If $k=\ell$, then the statement follows directly since both jobs got delayed by the same amount. If, on the other hand $k<\ell$, then $S_{J}^{2}=l_{k}+x$ for some $x\geq 0$ and $S_{J^{\prime}}^{2}=l_{\ell}+y$ for some $y\geq 0$. Hence, $S_{J^{\prime}}^{3}-S_{J}^{3}=(1+5\varepsilon)(l_{\ell}-l_{k})+x-y\geq l_{\ell}-l_{k}+x-y=S_{J^{\prime}}^{2}-S_{J}^{2}$. ∎

See 4.10

###### Proof.

If $C_{J}^{3}<f^{2\to 3}(p_{j}^{*})$, since $J$ is a long type-$j$ job, $C_{J}\geq p_{j}$. Therefore, ${\mathcal{S}}$ cannot start any job on $i$ at or after $C_{J}$ but before $p_{j}$. Thus, by construction, $\mbox{\({\mathcal{S}}\)}^{3}$ does not start any jobs on $i$ in $[C_{J}^{3},f^{2\to 3}(p_{j}^{*}))$. Moreover, since by Lemma 4.6 (iii) and (iv), $\mbox{\({\mathcal{S}}\)}^{3}$ also does not start any jobs on machine $i$ in the interval of length $\varepsilon p_{j}$ that starts at time $p_{j}^{*}$, the statement holds.

If $C_{J}^{2}\geq p_{j-1}^{*}$, since $J$ is on-par, we know that $S_{J}^{3}<f^{2\to 3}(p_{j-1}^{*})$, and, since $p_{j}\leq\varepsilon^{2}p_{j-1}\leq\varepsilon p_{j-1}$, we know that $C_{J}^{3}$ falls in the first interval after $f^{2\to 3}(p_{j-1}^{*})$. By the same argument as above, $\Pi^{3}$ does not start any jobs in the first two intervals after $f^{2\to 3}(p_{j-1}^{*})$, so the statement holds.

If $f^{2\to 3}(p_{j}^{*})\leq C_{J}^{3}<f^{2\to 3}(p_{j-1}^{*})$, let $S^{2}_{J}\in I_{b}$ for some index $b$, which implies that $S^{3}_{J}\in I_{b}^{\prime}$. Let $I_{k}$ be the interval that contains $C^{2}_{J}-2\varepsilon p_{j}$. Note that, since $C_{J}^{2}<p_{j-1}^{*}$, $I_{k}$ is at least two intervals earlier than the interval that contains $C^{2}_{j}$. Note that $l_{k}\geq C_{J}^{2}-3\varepsilon p_{j}$ and in turn that $l_{k}-S_{J}^{2}\geq(1-3\varepsilon)p_{j}$. It therefore suffices to show that

$$
(1-3\varepsilon)p_{j}(1+5\varepsilon)\geq p_{j},
$$

which holds for $\varepsilon\leq{2}/{15}$. ∎

See 4.11

###### Proof.

For parts (i) and (ii), it suffices, by Lemma 4.6 and the fact that $f^{i\to j}$ is the identity for $i,j\in\{1,2\}$, to show at any time $t$

- that the set of jobs started on machine $i$ until time $t$ under $\mbox{\({\mathcal{S}}\)}^{3}$ is exactly the same as that started on $i$ until time $f^{3\rightarrow 2}(t)$ under $\mbox{\({\mathcal{S}}\)}^{2}$, and
- that, for any job $J$ that has been started on $i$ with $S_{J}^{3}\leq t$, it holds:

  $$
  t-S_{J}^{3}\leq f^{3\rightarrow 2}(t)-S_{J}^{2}.
  $$

The first point directly follows because $f^{3\rightarrow 2}$ is monotone and, for any job $J$,

$$
S_{J}^{2}=f^{3\rightarrow 2}(S_{J}^{3}).
$$

The second point directly follows because $f^{3\rightarrow 2}$ is $1$-Lipschitz.

For part (iii), again by Lemma 4.6, we have that $\mbox{\({\mathcal{S}}\)}^{2}$ is idle on machine $i$ in the interval $[S_{i}^{+}(k)-(1+\varepsilon)\varepsilon p_{k},S_{i}^{+}(k))$. Thus, under $\mbox{\({\mathcal{S}}\)}^{2}$ no job is started in $I_{\ell-1}$ and the statement carries over also to $\mbox{\({\mathcal{S}}\)}^{3}$ and $I_{\ell-1}^{\prime}$ by construction of $\mbox{\({\mathcal{S}}\)}^{3}$. ∎

See 4.20

###### Proof.

First note that, until time $p_{j-1}^{\circ}$, the two sets $Q_{j}$ and $Q_{j-1}$ coincide. So if $t\leq p_{j-1}^{\circ}$, the lemma holds. If $t>p_{j-1}^{\circ}$, then $t\in\left\{l_{k}^{\prime}+i\varepsilon p_{j}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{j-1}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{j}<l_{k+1}^{\prime}-p_{j})\right\}$ and therefore $t_{1}<t<t_{2}-p_{j}$ for two consecutive timepoints $t_{1},t_{2}\in Q_{j-1}$, which implies that no $t^{\prime}\in Q_{j-1}$ exists such that $t<t^{\prime}<t+p_{j}$. ∎

See 4.21

###### Proof.

For on-par jobs that start in $I_{k}^{\prime}$, for $k\geq 1$, the lemma follows from the fact that $Q_{j}\cap[0,p_{j-1}^{\circ}]$ contains all $l_{k}^{\prime}\leq p_{j}^{\circ}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ starts on-par jobs only at such points. For a job $J$ that starts in $I_{0}^{\prime}$, note that its start time $S_{J}^{4}$ is determined by the jobs that precede it on the same machine. Since by Lemma 4.1 and the assumption that $1/\varepsilon$ is integer, $p_{j}$ is a multiple of $\varepsilon p_{n}$, for all $j\in\{1,\dots,N\}$, this aligns to the points in $Q_{n}\cap[0,p_{n}^{\circ}]$, which is a subset of $Q_{j}$, for all $j\in\{1,\dots,N\}$. For any ahead job $J$ of type $j$, schedule $\mbox{\({\mathcal{S}}\)}^{4}$ consecutively starts some number $N^{\prime}$ of jobs $J_{1},\dots,J_{N^{\prime}}$, starting at some time point $l_{k}^{\prime}$, $k\geq 1$, followed by $J$. Since $\mbox{\({\mathcal{S}}\)}^{4}$ orders the jobs large to small, we have $p_{J_{1}}\geq\dots\geq p_{J_{N^{\prime}}}\geq p_{j}$. Now, since by Lemma 4.1, $p_{j}$ divides $p_{j^{\prime}}$ for all $j^{\prime}\leq j$, the difference between the start time of $J$ and $l_{k}^{\prime}$ is divisible by $p_{j}$. Thus, since we assume $1/\varepsilon$ is an integer, the difference is also divisible by $\varepsilon p_{j}$ and therefore the start time of $J$ is an element of $Q_{j}$. ∎

See 4.22

###### Proof.

We need to show that the three properties in Definition 4.2 are satisfied.

Property (i), follows from Lemma 4.21.

Property (ii), follows from Lemma 4.18 for on-par jobs. For a type-$j$ ahead job $J$, note that it follows from Corollary 4.14 that any type-$j^{\prime}$ interval $I^{\prime}_{k}$ is idle from $l_{k+1}^{\prime}-3\varepsilon^{2}p_{j^{\prime}}$. By Lemma 4.20, either $J$ completes at time $C_{J}^{4}\in Q_{j}$ or $C_{J}^{4}>l_{k+1}^{\prime}-p_{j}\geq l_{k+1}^{\prime}-\varepsilon^{2}p_{j^{\prime}}>l_{k+1}^{\prime}-3\varepsilon^{2}p_{j^{\prime}}$, a contradiction.

Finally, property (iii) holds directly by construction: all schedules considered during the transformation satisfy this property by design. ∎

See 5.1

###### Proof.

(i) follows from Lemma 4.1, since $p_{G_{1}},\dots,p_{G_{\gamma}}$ are $\varepsilon^{2}$-separated. (ii) follows, from the fact that $p_{j}\geq p_{G_{h}}$ and that it suffices to round up $p_{j}$ by at most $\varepsilon p_{G_{h}}$ to $p_{j}^{\prime}\leq p_{j}+\varepsilon p_{G_{h}}\leq p_{j}+\varepsilon p_{j}\leq(1+\varepsilon)p_{j}$. ∎

See 6.1

###### Proof.

Suppose, at time $t\in Q$, a machine is available and there is an unprocessed job of type $j\in\mathcal{J}(t)$, but no job is started. Let $i$ be an available machine at time $t$ and consider $J$, the next job that is started on any machine, let $j^{\prime}$ be its type, $i^{\prime}$ the machine it is processed on, and $t^{\prime}$ the time at which it starts processing. Note that policy $\Pi^{\prime}$ did not gain any information between time $t$ and $t^{\prime}$, since no jobs started processing. Moreover, machine $i$ is idle between $t$ and $t^{\prime}$. If $j^{\prime}\in\mathcal{J}(t)$, we can start processing job $J$ (of type $j^{\prime}$) on machine $i$ at time $t$, and by switching the roles of machines $i$ and $i^{\prime}$, and inserting additional idle time where necessary as in the proof of Lemma 2.1, we have constructed another stratified policy with respect to $(Q_{G_{1}},\dots,Q_{G_{\gamma}})$ and $(p^{\circ}_{G_{1}},\dots,p^{\circ}_{G_{\gamma}})$ with smaller expected cost, contradicting optimality of $\Pi^{\prime}$.

If $j^{\prime}\notin\mathcal{J}(t)$, then by Lemma 4.20 (Lemma C.6) we have that $t+p_{j}\leq t^{\prime}$. That is, starting a job of type $j$ at time $t$ does not interfere with the start of job $J$ at time $t^{\prime}$, also not if $i=i^{\prime}$. Thus we can schedule a job of type $j$ on machine $i$ at time $t$, everything else kept the same, which again would decrease the expected cost of $\Pi^{\prime}$. ∎

See 6.4

###### Proof.

For each type $j$ there are $N_{j}$ possible values for $\nu_{j}$. Therefore, there are $\prod_{j}N_{j}\in\mbox{\(\textup{O}(\,N^{n}\,)\)}$ possible values for ${\boldsymbol{\nu}}$. ∎

For use in the proofs of the next two lemmas, for $h\in\{1,\dots,\gamma-1\}$, let $Q^{\prime}_{G_{h}}=\{t\in Q_{G_{h}}\mid t\geq p_{G_{h}}^{\circ}\}$, and let $Q^{\prime}_{G_{\gamma}}={Q}_{G_{\gamma}}$. Note that $\bigcup_{h=1}^{\gamma}Q^{\prime}_{G_{h}}=Q$ and for any $t,t^{\prime}\in Q^{\prime}_{G_{h}}$, $t\neq t^{\prime}$, we have $|t-t^{\prime}|\geq\frac{1}{2}\varepsilon p_{G_{h}}$. Furthermore, let $p^{\text{max}}_{G_{h}}=\max_{j\in G_{h}}p_{j}$ for all $h\in\{1,\dots,\gamma\}$.

See 6.5

###### Proof.

First, we show that, in any realization of job processing times, an optimal policy does not start any job after the $N{\varepsilon^{-2|G_{1}|-3}}$-rd time point in $Q^{\prime}_{G_{1}}$. To that end, note that all jobs can be started at time points in $Q^{\prime}_{G_{1}}$, since $Q_{G_{1}}\subseteq\dots\subseteq Q_{G_{N}}$. The number of time points from $Q^{\prime}_{G_{1}}$ “crossed” by any one job is bounded from above by

$$
\left\lceil\frac{p^{\text{max}}_{G_{1}}}{\frac{\varepsilon}{2}p_{G_{1}}}\right\rceil\leq\left\lceil\frac{2p^{\text{max}}_{G_{1}}}{\varepsilon\,\varepsilon^{2(|G_{1}|-1)}p^{\text{max}}_{G_{1}}}\right\rceil=\left\lceil 2\varepsilon^{-2|G_{1}|+1}\right\rceil\leq 2\varepsilon^{-2|G_{1}|+1}+1 \tag{6}
$$

Here, the first inequality follows from (4). After any job’s completion time an additional idle time may occur in accordance with the second property of stratified policies. This idle time is until at most the next time point in $Q^{\prime}_{G_{1}}$. This adds another crossed time point for a total of $2\varepsilon^{-2|G_{1}|+1}+2\leq\varepsilon^{-2|G_{1}|}$, where the latter inequality holds for $\varepsilon\leq 1/3$. Therefore, even if we schedule *all* jobs on a single machine, we need to consider at most $N{\varepsilon^{-2|G_{1}|}}$ time points in $Q^{\prime}_{G_{1}}$. Thus, the DP does not need to start any job after the $N{\varepsilon^{-2|G_{1}|}}$-th time point in $Q^{\prime}_{G_{1}}$, and there are at most $N{\varepsilon^{-2|G_{1}|}}$ relevant $Q^{\prime}_{G_{1}}$ time points. We proceed to argue by induction on the type groups.

Our induction hypothesis (IH) is: There are at most $\prod_{i=1}^{\ell}N{\varepsilon^{-2|G_{i}|}}$ relevant $Q^{\prime}_{G_{\ell}}$ time points. Assume that IH holds. In between two consecutive time points in $Q^{\prime}_{G_{\ell}}$, only jobs in $\cup_{i=\ell+1}^{N}G_{i}$ can be started at time points in $Q^{\prime}_{G_{\ell+1}}$. Jobs of the largest type in $\cup_{i=\ell+1}^{\gamma}G_{i}$ cross at most ${\varepsilon^{-2|G_{\ell+1}|}}$ such time points, including idle time after the completion of a job. Therefore, even if we schedule all those jobs on a single machine between two consecutive time points in $Q^{\prime}_{G_{\ell}}$, we need at most $N{\varepsilon^{-2|G_{\ell+1}|}}$ time points in $Q^{\prime}_{G_{\ell+1}}$. In other words, there are at most $N{\varepsilon^{-2|G_{\ell+1}|}}$ relevant $Q^{\prime}_{G_{\ell+1}}$ time points between two consecutive time points in $Q^{\prime}_{G_{\ell}}$. Similarly, there are at most $N{\varepsilon^{-2|G_{\ell+1}|}}$ relevant $Q^{\prime}_{G_{\ell+1}}$ time points before the first time point in $Q^{\prime}_{G_{\ell}}$. Therefore, there are at most $\prod_{i=1}^{\ell+1}N{\varepsilon^{-2|G_{i}|}}$ relevant $Q^{\prime}_{G_{\ell+1}}$ time points in total. Finally, recall that $Q=Q^{\prime}_{G_{\gamma}}=Q_{G_{\gamma}}$, and note that $\prod_{i=1}^{\gamma}N{\varepsilon^{-2|G_{i}|}}\leq({N^{\gamma}}{\varepsilon^{-2n}})\leq N^{n}\varepsilon^{-2n}$. ∎

See 6.7

###### Proof.

First we partition the entries of vector $\mathbf{m}=(m_{1},\dots,m_{m})$. Note that, by construction (Definition 6.2), each value $m_{i}$ is an element of $Q$. We partition the values $m_{i}$ by type group $G_{h}$ as follows: Define subprofile $\mathbf{m}_{h}$ of $\mathbf{m}$ by taking only values $m_{i}$ with $m_{i}\in Q^{\prime}_{G_{h}}$ and $m_{i}\notin Q^{\prime}_{G_{h-1}}$. We argue by separately counting subprofiles $\mathbf{m}_{h}$, for all $h\in\{1,\dots,\gamma\}$. Note that $\mathbf{m}_{1},\dots,\mathbf{m}_{\gamma}$ uniquely determine $\mathbf{m}$, since all values are lexicographically ordered.

Consider a value $m_{i}$ of $\mathbf{m}_{h}$, which is the result of an updated machine load profile following Definition 6.2 at some time $t\leq t^{*}$. Therefore,

$$
m_{i}\leq t^{*}+p^{\text{max}}_{G_{h}}+t^{\text{IDLE}}\,,
$$

where $t^{\text{IDLE}}$ denotes the time between $t^{*}+p^{\text{max}}_{G_{h}}$ and the next time point in $Q^{\prime}_{G_{h}}$. We can view the subprofile $\mathbf{m}_{h}$ as a *staircase* with steps of unit height and the end point of any step a time point from $Q^{\prime}_{G_{h}}$. We know that $[t^{*}+p^{\text{max}}_{G_{h}},t^{*}+p^{\text{max}}_{G_{h}}+t^{\text{IDLE}}]$ contains exactly one time point from $Q^{\prime}_{G_{h}}$, while $[t^{*},t^{*}+p^{\text{max}}_{G_{h}}]$ contains at most

$$
\left\lceil p^{\text{max}}_{G_{h}}/(\tfrac{\varepsilon}{2}p(G_{h}))\right\rceil\leq 2\varepsilon^{-2|G_{h}|+1}+1
$$

time points from $Q^{\prime}_{G_{h}}$, by (6). Therefore, the total number of time points in $Q^{\prime}_{G_{h}}\cap[t^{*},t^{*}+p^{\text{max}}_{G_{h}}+t^{\text{IDLE}}]$ is bounded by ${2\varepsilon^{-2|G_{h}|+1}}+2\leq\varepsilon^{-2|G_{h}|}$ (for $\varepsilon\leq 1/3$). With $k:=\varepsilon^{-2|G_{h}|}$, denote by $x_{i}$ the number of machines from $\mathbf{m}_{h}$ that have the same load, which is one of the at most $k$ different time points. Then $x_{1}+\cdots+x_{k}\leq m$. Recall that the number of different solutions to the equation $x_{1}+\cdots+x_{k}=m$ with integers $x_{i}\geq 0$ equals $\binom{k+m-1}{k-1}$. Therefore we can bound the number of different subprofiles $\mathbf{m}_{h}$ by

$$
\binom{\varepsilon^{-2|G_{h}|}+m}{\varepsilon^{-2|G_{h}|}}\leq\binom{\varepsilon^{-2z}+m}{\varepsilon^{-2z}}\in\mbox{\(\textup{O}\left(m^{\varepsilon^{-2z}}\right)\)}\,.
$$

For all groups, $h=1,\dots,\gamma$, together, this implies the lemma. ∎

See 6.9

###### Proof.

By Lemma 6.1, the dynamic program described by (5) computes an optimal stratified policy with respect to $(Q_{1},\dots,Q_{n})$ and $(p^{\circ}_{1},\dots,p^{\circ}_{n})$ according to Definition 5.2. The claim on the computation time follows from Lemma 6.8 when $n\in\mbox{\(\textup{O}(\,1\,)\)}$. This is because the recursion of the dynamic program itself in (5) takes polynomial time. To see why, observe that there are $\textup{O}(\,n\,)$ job types to possibly start next, and moreover, the computation of $\mathbf{m}^{j}$ and $\mathbf{m}^{0}$ from $\mathbf{m}$ is polynomial, too. Clearly, to avoid generating (exponentially many) duplicates of identical sub-trees in the recursion tree, one needs to maintain a corresponding lookup table for previously computed profiles $(\mathbf{m},{\boldsymbol{\nu}})$. The size of this lookup table however is polynomially bounded by Lemma 6.8. ∎

## Appendix C Adapted Claims for Grouped Size Parameters

### C.1 Phase 1

The first modification is necessary in Phase 1 when generating enough idle time for subsequent phases, and in the proof of Lemma 4.3 which reconfirms the existence of a corresponding scheduling policy $\Pi^{1}$ that leaves enough idle time. With job sizes separated into groups $G_{1},\dots,G_{\gamma}$, define

**Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$:** Start job $J$ at time

$$
S_{J}^{1}=\begin{cases}S_{J}&\text{if \(S_{J}<p_{G_{\gamma-1}}\)}\\
S_{J}+(1+\varepsilon)\varepsilon\sum\limits_{k=h}^{\gamma-1}\left(\sum\limits_{i=k+1}^{\gamma}|G_{i}|+3\right)p_{G_{k}}&\text{if \(h\in\{2,\dots,\gamma-1\}\), s.t.\ \(p_{G_{h}}\leq S_{J}<p_{G_{h-1}}\)}\\
S_{J}+(1+\varepsilon)\varepsilon\sum\limits_{k=1}^{\gamma-1}\left(\sum\limits_{i=k+1}^{\gamma}|G_{i}|+3\right)p_{G_{k}}&\text{if \(p_{G_{1}}\leq S_{J}\)}\end{cases}
$$

on the same machine as in ${\mathcal{S}}$.

Analogous to the definitions of $S^{+}_{i}(j)$, $C^{+}_{i}(j)$, and $C^{\star}_{i}(j)$, for all types $j$, redefine $S^{+}_{i}(h)$, $C^{+}_{i}(h)$, and $C^{\star}_{i}(h)$, for all groups $h$:

$$
C^{+}_{i}(h)=C^{\star}_{i}(h)+(1+\varepsilon)\varepsilon\sum\limits_{k=h}^{\gamma-1}\left(\sum\limits_{i=k+1}^{\gamma}|G_{i}|+3\right)p_{G_{k}}\,,
$$

and

$$
S^{+}_{i}(h):=\begin{cases}C^{+}_{i}(h^{\prime})+(1+\varepsilon)\varepsilon\left(\sum\limits_{i=k+1}^{\gamma}|G_{i}|+3\right)p_{G_{h^{\prime}}}&\begin{tabular}[]{l}\text{if \(h^{\prime}\in\{2,\dots,\gamma-1\}\),}\\
\text{s.t.\ \(p_{G_{h^{\prime}}}\leq C^{+}_{i}(h)<p_{G_{h^{\prime}-1}}\)}\end{tabular}\\
C^{+}_{i}(1)+(1+\varepsilon)\varepsilon\left(\sum\limits_{i=2}^{\gamma}|G_{i}|+3\right)p_{G_{1}}&\text{if \(p_{G_{1}}\leq C^{+}_{i}(h)\)}\end{cases}\,.
$$

Where, $C^{\star}_{i}(h)$ is the first completion time at or after $p_{G_{h}}$ on machine $i$ in ${\mathcal{S}}$. If on some machine $i$ no job ends after time $p_{G_{h}}$, let $C^{\star}_{i}(h)=\infty$. The proofs for the two subsequent lemmas of Phase 1 are analogous to the ones in Section 4. As a matter of fact, the bound on the start times of the jobs in $\mbox{\({\mathcal{S}}\)}^{1}$ remains exactly the same as in the case without type groups.

###### Lemma C.1 (Corresponding to Lemma 4.3).

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{1}$ is feasible, and there exists a policy $\Pi^{1}$ such that $\mbox{\({\mathcal{S}}\)}(\Pi^{1})=\mbox{\({\mathcal{S}}\)}^{1}$, and for every job $J$, $S_{J}^{1}\leq(1+(2n+4)(1+\varepsilon)\varepsilon)S_{J}$.*

### C.2 Phase 2

For Phase 2, we first define for all $h\in\{1,\dots,\gamma\}$

$$
p_{G_{h}}^{*}=p_{G_{h}}+(1+\varepsilon)\varepsilon\sum\limits_{k=h}^{\gamma-1}\left(\sum\limits_{i=k+1}^{\gamma}|G_{i}|+3\right)p_{G_{k}}\,,
$$

and

###### Definition C.2 (Ahead and on-par types).

*In $\mbox{\({\mathcal{S}}\)}^{i}$, at time $t$, we say that type $j\in\{1,\dots,n\}$ from group $G_{h}$ is an *ahead type* if $f^{i\to 1}(t)\geq p_{G_{h}}^{*}$, otherwise it is an *on-par type*. Additionally, we say that a job $J$ of type $j$ is an *ahead job* if $j$ is an ahead type at time $S^{i}_{J}$, the start time of $J$, and, similarly, that it is an *on-par job* if $j$ is on-par at time $S^{i}_{J}$.*

The functions $f^{i\to j}$ are defined analogously to how they are defined in Section 4.

Now, the definition of Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is exactly the same as in Section 4.2 with (slightly) adapted number of reserved spaces and interval lengths.

###### Lemma C.3 (Corresponding to Lemma 4.5).

*Stochastic schedule $\mbox{\({\mathcal{S}}\)}^{2}$ is feasible.*

###### Lemma C.4 (Corresponding to Lemma 4.6).

*The following hold:*

- (i) *For any time* $t\geq 0$*, the number of on-par jobs of type* $j$ *that* $\mbox{\({\mathcal{S}}\)}^{2}$ *has started on machine* $i$ *at time* $t$ *is equal to the number of on-par jobs of type* $j$ *that* $\mbox{\({\mathcal{S}}\)}^{1}$ *has started on machine* $i$ *by time* $t$*.*
- (ii) *For any* $t\geq S^{+}_{i}(h)$ *and type* $j$ *that is ahead at* $p^{*}_{G_{h}}$*: if* $\mbox{\({\mathcal{S}}\)}^{2}$ *has not started all type-*$j$ *jobs by* $t$*, then* $V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{2})>V_{j}(t,i,\mbox{\({\mathcal{S}}\)}^{1})+\varepsilon p{G_{h}}$*.*
- (iii) *In* $\mbox{\({\mathcal{S}}\)}^{2}$*, machine* $i$ *is idle throughout the intervals* $[C^{+}_{i}(h),C^{+}_{i}(h)+2(1+\varepsilon)\varepsilon p_{G_{h}})$ *and* $[S^{+}_{i}(h)-(1+\varepsilon)\varepsilon p_{G_{h}},S^{+}_{i}(h))$*, for all* $h\in\{1,\dots,\gamma-1\}$*.*
- (iv) *In* $\mbox{\({\mathcal{S}}\)}^{2}$*, machine* $i$ *does not start any jobs in* $[p_{G_{h}}^{*},C^{+}_{i}(h))$*, for all* $h\in\{1,\dots,\gamma-1\}$*.*

### C.3 Phase 3

We define time points $l_{0},\dots$ and the corresponding intervals $I_{0},\dots$ analogously to how we do so in Section 4.3. Obviously, instead of associating intervals to types, we now associate them to groups. We say that an interval $I_{k}$ is a group-$h$ interval if $I_{k}\subseteq[p_{G_{h}}^{*},p_{G_{h-1}}^{*})$. Note that a group-$h$ interval has length at least $\frac{\varepsilon}{2}p_{G_{h}}$ and at most $\varepsilon p_{G_{h}}$.

###### Lemma C.5 (Corresponding to Lemma 4.12).

*The total volume of ahead jobs started on a machine $i$ under $\mbox{\({\mathcal{S}}\)}^{2}$ in a group-$h$ interval $I_{k}$ is strictly less $(1+\varepsilon)\varepsilon p_{G_{h}}$ and if $\mbox{\({\mathcal{S}}\)}^{2}$ starts a long on-par job on $i$ within $I_{k}$ then it is strictly less than $\varepsilon p_{G_{h}}$.*

The remainder of Phase 3 is identical to Phase 3 without groups, i.e., ignoring the groups completely.

### C.4 Phase 4

Phase 4 with groups is identical to Phase 4 without groups, i.e., ignoring the groups completely, up to the definition of the sets of time points $Q_{G_{1}},\dots,Q_{G_{\gamma}}$ and the points $p^{\circ}_{G_{1}},\dots,p^{\circ}_{G_{\gamma}}$, as described in Definition 5.3, and the following lemmas.

###### Lemma C.6 (Corresponding to Lemma 4.20).

*Let $t\in Q_{G_{h}}$, if there is a $t^{\prime}\in Q_{G_{h-1}}$ such that $t<t^{\prime}<t+p^{\text{max}}_{G_{h}}$, then $t\in Q_{G_{h-1}}$.*

###### Proof.

First note that, until time $p_{G_{h-1}}^{\circ}$, the two sets $Q_{G_{h}}$ and $Q_{G_{h-1}}$ coincide. So if $t\leq p_{G_{h-1}}^{\circ}$, the lemma holds. If $t>p_{G_{h-1}}^{\circ}$, then

$$
t\in\left\{l_{k}^{\prime}+i\varepsilon p_{G_{h}}\,\middle|\,(k,i\in\mathbb{N}_{0})\wedge(l_{k}^{\prime}\geq p_{G_{h-1}}^{\circ})\wedge(l_{k}^{\prime}+i\varepsilon p_{G_{h}}<l_{k+1}^{\prime}-p^{\text{max}}_{G_{h}})\right\}
$$

and therefore $t_{1}<t<t_{2}-p^{\text{max}}_{G_{h}}$ for two consecutive timepoints $t_{1},t_{2}\in Q_{G_{h-1}}$, which implies that no $t^{\prime}\in Q_{G_{h-1}}$ exists such that $t<t^{\prime}<t+p^{\text{max}}_{G_{h}}$. ∎

###### Lemma C.7 (Corresponding to Lemma 4.21).

*In $\mbox{\({\mathcal{S}}\)}^{4}$, any job of type $j$ starts at a timepoint in $Q_{G(j)}$.*

###### Proof.

For on-par jobs that start in $I_{k}^{\prime}$, for $k\geq 1$,, the lemma follows the fact that $Q_{G(j)}\cap[0,p_{j}^{\circ}]$ contains all $l_{k}^{\prime}\leq p_{G(g)}^{\circ}$ and $\mbox{\({\mathcal{S}}\)}^{4}$ starts on-par jobs only at such points. For a job $J$ that starts in $I_{0}^{\prime}$, note that its start time $S_{J}^{4}$ is determined by the jobs that precede it on the same machine that are long. Since by Lemma 5.1 and the assumption that $\frac{1}{\varepsilon}$ is integer, $p_{j}$ is a multiple of $\varepsilon p_{G_{\gamma}}$, for all $j\in\{1,\dots,N\}$, this aligns to the points in $Q_{G_{\gamma}}\cap[0,p_{n}^{\circ}]$, which is a subset of $Q_{G_{h}}$, for all $h\in\{1,\dots,\gamma\}$. For any ahead job $J$ of type $j\in G_{h}$, note that from some timepoint $l_{k}^{\prime}\in Q_{G_{h^{\prime}}}$, for some $h^{\prime}<h$, schedule $\mbox{\({\mathcal{S}}\)}^{4}$ consecutively starts some number $N^{\prime}$ of long jobs $J_{1},\dots,J_{N^{\prime}}$, followed by $J$. Since $\mbox{\({\mathcal{S}}\)}^{4}$ orders the jobs large to small, we have $p_{J_{1}}\geq\dots\geq p_{J_{N^{\prime}}}\geq p_{G_{h}}$. Now, since by Lemma 5.1 $\varepsilon p_{G_{h}}$ divides $p_{\bar{j}}$ for all $\bar{j}\leq j$, the difference between the start time of $J$ and $l_{k}^{\prime}$ is divisible by $\varepsilon p_{G_{h}}$. Thus, by construction, the start time of $J$ an element of $Q_{G_{h}}$. ∎

###### Lemma C.8 (Corresponding to Lemma 4.22).

$\mbox{\({\mathcal{S}}\)}^{4}$ *is stratified with respect to $(Q_{G_{1}},\dots,Q_{G_{\gamma}})$ and $(p_{G_{1}}^{\circ},\dots,p_{G_{\gamma}}^{\circ})$.*

###### Proof.

The proof is identical to the proof of Lemma 4.22. ∎