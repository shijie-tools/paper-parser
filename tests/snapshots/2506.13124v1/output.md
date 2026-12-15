# Parameter Recovery Study on IZI—a Bayesian Analysis Tool for Emission Lines from H ii Regions and Star-forming Galaxies

2026

Parameter Recovery Study on IZI—a Bayesian Analysis Tool for Emission Lines from

H

ii

Regions and Star-forming Galaxies

–

References

## Abstract

We present a series of parameter recovery test results of the Bayesian analysis tool IZI, which analyses emission lines from H ii regions and star-forming galaxies and returns the estimates of the gas metallicity $12+\text{log\,(O/H)}$, ionisation parameter $\text{log}\,q$, and nebular emission-line colour excess $E(B-V)$. We created several mock datasets using IZI to represent a few different ideal or realistic datasets and performed parameter estimation on the mock data with IZI. We found that IZI underestimated or overestimated the parameters by approximately 1-$\sigma$ or greater when the model error was included, even when using all emission lines available in the model grids. We strongly recommend that IZI users run parameter recovery tests adjusted for their data before interpreting the IZI estimates. To encourage the appropriate use of IZI, we also share a script for parameter recovery tests. The cause of IZI’s biased estimation is the substantial model error in the likelihood term, which varies with the model parameters. We thus note that any parameter estimation with a substantial, varying model error in the likelihood term could return biased estimates for the model parameters, such as in the case of NebulaBayes, another Bayesian analysis tool for photoionisation emission lines. We also note two issues relevant to setting the $\text{log}\,q$ prior using the observed line ratio [S III]$\lambda\lambda 9068,9532$ / [S II]$\lambda 6717,6731$ (the mismatch of line flux terms and violation of Bayes’ theorem) and propose a way to avoid the issues.

###### Keywords:

galaxies: star formation — galaxies: abundances — (ISM:)

H

ii

regions — ISM: abundances — methods: statistical — software: data analysis

## 1 Introduction

Galaxies evolve in diverse manners since their formation over the cosmic time. They merge ([Conselice et al., 2003](#ref-14); [Tacconi et al., 2008](#ref-59); [Lotz et al., 2011](#ref-38)), change their morphologies ([Brinchmann et al., 1998](#ref-7); [Lotz et al., 2008](#ref-37); [Conselice, 2014](#ref-13)) and colours ([Bell et al., 2004](#ref-4); [Whitaker et al., 2011](#ref-61)), accrete nearby gas ([Block et al., 2002](#ref-6); [Sancisi et al., 2008](#ref-52); [Papovich et al., 2011](#ref-46)), form new stars of diverse masses ([Kennicutt, 1998](#ref-28); [Madau & Dickinson, 2014](#ref-39)), and enrich themselves with newly synthesised elements from supernovae ([Nomoto et al., 2013](#ref-44)). Among these processes, star formation is of special interest, because it changes the properties of galaxies in various ways. Star formation consumes gas and dust, which are the raw materials for new stars ([McKee & Ostriker, 2007](#ref-41); [Zinnecker & Yorke, 2007](#ref-65); [Klessen & Glover, 2023](#ref-32)); adds new stars, which changes the galaxy’s spectrum ([Conroy, 2013](#ref-12)); and generates ultraviolet radiation and stellar winds, which ionise and transform surrounding environments ([Yorke, 1986](#ref-63); [Shields, 1990](#ref-54); [Puls et al., 2008](#ref-49); [Eldridge & Stanway, 2022](#ref-18)). Recently formed massive stars ($\gtrsim 8\,M_{\odot}$, [Zinnecker & Yorke 2007](#ref-65)) create ionised regions around themselves—H ii Regions—where diverse emission lines emanate ([Osterbrock & Ferland, 2005](#ref-45)). These emission lines enable astronomers to extract the host galaxy’s properties, such as the gas metallicity, and multiple methods have been developed for gas metallicity estimation. These methods use the electron temperature, metal recombination lines, photoionisation model, and strong emission lines ([Peimbert et al., 2017](#ref-48); [Maiolino & Mannucci, 2019](#ref-40); [Aller, 1954](#ref-2); [Peimbert, 1967](#ref-47); [Kewley & Dopita, 2002](#ref-30)).

Among such methods, photoionisation models have several advantages in gas metallicity estimations ([Maiolino & Mannucci, 2019](#ref-40)). It has no limits on the parameter range that can be explored in principle and provides information about the ionisation property in addition to the metallicity. It enables calibrating strong emission lines, where the direct electron-temperature method is unfavourable. IZI, coined from ‘I’nferring the gas metallicity (‘Z’) and ‘I’onization parameter, is an analysis tool that uses photoionisation model grids ([Blanc et al., 2015](#ref-5); [Mingozzi et al., 2020](#ref-42)). IZI analyses the emission line ratios and returns Bayesian estimates of the gas metallicity, ionisation parameter, and nebular emission-line colour excess. Numerous studies have used IZI for their analyses, and their topics are diverse—for example, the impact of diffuse ionised gas on the emission-line ratios from star-forming galaxies ([Zhang et al., 2017](#ref-64)), evolution of the dust-to-metal ratios in galaxies ([De Vis et al., 2019](#ref-15)), metallicity variations across galactic disks ([Kreckel et al., 2019](#ref-34)), host galaxy of a fast radio burst source ([Xu et al., 2022](#ref-62)), galactic azimuthal variations of oxygen abundance ([Ho et al., 2017](#ref-25)), mass-metallicity relation in galaxies ([Barrera-Ballesteros et al., 2017](#ref-3)), value-added catalogue of galactic spectral energy distributions ([Chilingarian et al., 2017](#ref-10)), and Ly $\alpha$ emitter at the epoch of reionisation ([Jung et al., 2024](#ref-27)).

Meanwhile, [Shinn (2020)](#ref-55) reported a possible overestimation of model parameters in studying the gas metallicity estimation of star-forming galaxies. [Shinn (2020)](#ref-55) modelled emission line fluxes based on the relationships between the metallicity and line-flux ratios, which is used in the strong line method described above ([Peimbert et al., 2017](#ref-48); [Maiolino & Mannucci, 2019](#ref-40)). [Shinn (2020)](#ref-55) found that the nebula emission-line colour excess and intrinsic emission-line fluxes can be overestimated by up to a factor of five and showed that the overestimation stems from the model error in the likelihood term, which varies with model parameter. Considering this, we noticed that IZI includes the same type of model error in its likelihood term. This naturally led us to investigate IZI further, since the model error might cause an underestimation or overestimation of the model parameters, in which case we aim to guide the community on the proper use of IZI.

Here, we present a series of results on a parameter recovery test of IZI. We created several mock datasets using IZI that represent different ideal or realistic cases and performed parameter estimation on the mock data using IZI. IZI should recover the values of the input model parameter used to create the mock data if it does not suffer from any estimation bias; however, we found that one parameter was underestimated or overestimated by more than 1-$\sigma$ for the mock datasets mimicking realistic observations when the model error was included in the likelihood term.

## 2 IZI: Bayesian Analysis Tool for Emission Lines from H II Regions and Star-forming Galaxies

IZI is a Bayesian analysis tool for emission lines from H ii regions and star-forming galaxies. It was originally written in IDL by [Blanc et al. (2015)](#ref-5) and designed to return the estimates of gas metallicity and ionisation parameter from the Bayesian analysis of the emission line fluxes from observations and photoionisation model grids. Subsequently, [Mingozzi et al. (2020)](#ref-42) modified IZI to include a third parameter—nebula emission-line colour excess ($E(B-V)$)—porting the code to Python. This modification enabled $E(B-V)$ inferencing using IZI considering the nebula temperature variation, which is generally neglected when deriving $E(B-V)$ using the Balmer decrement, by simultaneously determining the gas metallicity, ionisation parameter, and colour excess ([Mingozzi et al., 2020](#ref-42)). The gas metallicity estimate is given by the oxygen abundance $12+\text{log\,(O/H)}$ ([Maiolino & Mannucci, 2019](#ref-40)), and the ionisation parameter estimate is given by $\text{log}\,q$, where the ionisation parameter $q$ is defined as the ratio of ionising photon number flux (the number of ionising photons impinging a unit area per unit time) to particle (atom + ion) number density; $q=\mathcal{U}\times c$, where $\mathcal{U}$ and $c$ are the dimensionless ionisation parameter and speed of light, respectively ([Dopita et al., 2013](#ref-17); [Blanc et al., 2015](#ref-5); [Mingozzi et al., 2020](#ref-42)). For photoionisation model grids, IZI employs several model grids calculated using photoionisation codes such as CLOUDY ([Ferland et al., 1998](#ref-19); [Ferland et al., 2017](#ref-20)) or MAPPINGS ([Sutherland & Dopita, 1993](#ref-58); [Allen et al., 2008](#ref-1); [Dopita et al., 2013](#ref-17)). IZI has been updated further, such as by changing the posterior sampling method ([Congiu et al., 2023](#ref-11)).

To obtain the estimates of $12+\text{log\,(O/H)}$, $\text{log}\,q$ and $E(B-V)$, IZI performs Bayesian parameter estimation based on Bayes’ theorem ([Sivia & Skilling, 2006](#ref-57); [von Toussaint, 2011](#ref-66); [Sharma, 2017](#ref-53)), given as

$$
p(H|D,I) = \frac{p(D|H,I)\,p(H|I)}{p(D|I)} \tag{1}
$$

or

$$
\text{Posterior}\;= \frac{\text{Likelihood}\times\text{Prior}}{\text{Evidence}}, \tag{2}
$$

where $p(\cdot|\cdot)$, $H$, $D$, and $I$ denote the conditional probability, hypothesis (model parameters), data, and background information, respectively. The evidence is a constant quantity independent of the model parameters; hence the likelihood and prior determine the shape of the posterior distribution along the model parameters.

The likelihood is calculated in IZI by comparing the emission line fluxes from the observation and photoionisation model grid, assuming a Gaussian distribution of each emission line flux ([Blanc et al., 2015](#ref-5); [Mingozzi et al., 2020](#ref-42)). The likelihood has the same form in both IZI versions of [Blanc et al. (2015)](#ref-5) and [Mingozzi et al. (2020)](#ref-42) and is given as

$$
p(D|H,I)=\prod_{i=1}^{n}\frac{1}{\sqrt{2\pi\left(e_{i}^{2}+\epsilon^{2}\,f_{i}^{\prime 2}\right)}}\,\mathrm{exp}\left[-\frac{\left(f_{i}-f_{i}^{\prime}\right)^{2}}{2\left(e_{i}^{2}+\epsilon^{2}\,f_{i}^{\prime 2}\right)}\right], \tag{3}
$$

where $f_{i}$, $e_{i}$, $f_{i}^{\prime}$, $i$, and $n$ indicate the observed line flux, observed line flux error[^1], reddened model line flux, index for each emission line, and total number of emission lines, respectively. The parameter $\epsilon$ is a systematic fractional error term that represents the uncertainty of the emission line flux from the photoionisation model grid; this stems from the fact that the metallicities estimated using the photoionisation models differ from those estimated using empirical diagnostics ([Kewley & Ellison, 2008](#ref-31); [Dopita et al., 2013](#ref-17); [Blanc et al., 2015](#ref-5)). Taking into account this metallicity discrepancy, [Blanc et al. (2015)](#ref-5) adopted 0.1 dex for $\epsilon$, and [Mingozzi et al. (2020)](#ref-42) modified $\epsilon$ for H ${\alpha}$ as 0.01 dex to give H ${\alpha}$ more weight than the other lines when estimating the model parameters. When calculating the likelihood, IZI uses the normalised line fluxes from the observation and photoionisation model grid instead of the line fluxes, because it requires an additional scaling model parameter. The observed emission line fluxes are normalised by the H ${\beta}$ flux or the strongest line flux when H ${\beta}$ is not available. The reddened model emission line fluxes are correspondingly normalised. IZI provides diverse photoionisation model grids, including the model calculations of [Levesque et al. (2010)](#ref-35); [Dopita et al. (2013)](#ref-17); [Pérez-Montero (2014)](#ref-50); [Byler et al. (2017)](#ref-8). These model grids provide normalised, intrinsic emission line flux for given $12+\text{log\,(O/H)}$ and $\text{log}\,q$. The reddened model emission line fluxes are calculated from these intrinsic line fluxes for a given $E(B-V)$ using the Calzetti attenuation law ([Calzetti et al., 2000](#ref-9)).

[^1]: Although ‘uncertainty’ may be more accurate than the term ‘error,’ we use ‘error’ in this paper for consistency with earlier descriptions of IZI.

By default, the priors are set as uniform in IZI. The parameter ranges of $\text{log}\,q$ and $12+\text{log\,(O/H)}$ are limited to the parameter coverages of the photoionisation model grids, while that of $E(B-V)$ is limited to (0, 1). IZI also provides an option for the priors of $\text{log}\,q$ and $12+\text{log\,(O/H)}$ to have a Gaussian distribution. [Mingozzi et al. (2020)](#ref-42) used this Gaussian prior to restrict $\text{log}\,q$ with the line ratio of [S III]$\lambda\lambda 9068,9532$ / [S II]$\lambda 6717,6731$ from observations. We discuss two issues related to this prior setting (the mismatch of line flux terms and violation of Bayes’ theorem) in Section 4.2.

The posterior, which is proportional to (likelihood $\times$ prior), is determined by the Markov chain Monte Carlo (MCMC) sampling in IZI. The MCMC method determines the shape of the posterior by randomly sampling the posterior, visiting regions with higher probability more frequently ([Hogg & Foreman-Mackey, 2018](#ref-26); [Sharma, 2017](#ref-53); [von Toussaint, 2011](#ref-66)). IZI employs the affine-invariant ensemble sampler called emcee for MCMC sampling ([Foreman-Mackey et al., 2013](#ref-21); [Foreman-Mackey et al., 2019](#ref-22)). When the sampling is finished, IZI returns the resultant samples of the three model parameters—$12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$—from which we can plot the posterior distribution.

## 3 Parameter Recovery Tests of IZI and Results

**Table 1:** Mock data configuration and corresponding specifications.

| name | SNR<sup>a</sup> | log $\epsilon$<sup>b</sup> | $12+\text{log\,(O/H)}$<sup>c</sup> | log $q$<sup>d</sup> | $E(B-V)$<sup>e</sup> | modelled emission lines <sup>f</sup> |
| --- | --- | --- | --- | --- | --- | --- |
| mock_snr100 | 100 | -$\infty$ | 8.8 | 7.1 | 0.1 | C ii 1335, C iv 1549, C iii] 1908, C ii] 2324, [O ii] 3726 |
|  |  |  |  |  |  | [O ii] 3729, [Ne iii] 3869, [S ii] 4069, H $\gamma$, [O iii] 4363 |
|  |  |  |  |  |  | He i 4471, [O iii] 4959, [O iii] 5007, He i 5016, [Ar iii] 5192 |
|  |  |  |  |  |  | [N i] 5198, [N ii] 5755, He i 5875, [O i] 6300, [S iii] 6312 |
|  |  |  |  |  |  | [N ii] 6548, H $\alpha$, [N ii] 6584, He i 6678, [S ii] 6717 |
|  |  |  |  |  |  | [S ii] 6731, [Ar iii] 7136, [O ii] 7318, [Ar iii] 7751, [S iii] 9068 |
|  |  |  |  |  |  | [S iii] 9532 |
| mock_snr010_a | 10 | -$\infty$ | 8.8 | 7.1 | 0.1 | C ii 1335, C iv 1549, C iii] 1908, C ii] 2324, [O ii] 3726 |
|  |  |  |  |  |  | [O ii] 3729, [Ne iii] 3869, [S ii] 4069, H $\gamma$, [O iii] 4363 |
|  |  |  |  |  |  | He i 4471, [O iii] 4959, [O iii] 5007, He i 5016, [Ar iii] 5192 |
|  |  |  |  |  |  | [N i] 5198, [N ii] 5755, He i 5875, [O i] 6300, [S iii] 6312 |
|  |  |  |  |  |  | [N ii] 6548, H $\alpha$, [N ii] 6584, He i 6678, [S ii] 6717 |
|  |  |  |  |  |  | [S ii] 6731, [Ar iii] 7136, [O ii] 7318, [Ar iii] 7751, [S iii] 9068 |
|  |  |  |  |  |  | [S iii] 9532 |
| mock_snr010_b | 10 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | C ii 1335, C iv 1549, C iii] 1908, C ii] 2324, [O ii] 3726 |
|  |  |  |  |  |  | [O ii] 3729, [Ne iii] 3869, [S ii] 4069, H $\gamma$, [O iii] 4363 |
|  |  |  |  |  |  | He i 4471, [O iii] 4959, [O iii] 5007, He i 5016, [Ar iii] 5192 |
|  |  |  |  |  |  | [N i] 5198, [N ii] 5755, He i 5875, [O i] 6300, [S iii] 6312 |
|  |  |  |  |  |  | [N ii] 6548, H $\alpha$, [N ii] 6584, He i 6678, [S ii] 6717 |
|  |  |  |  |  |  | [S ii] 6731, [Ar iii] 7136, [O ii] 7318, [Ar iii] 7751, [S iii] 9068 |
|  |  |  |  |  |  | [S iii] 9532 |
| mock_snr010_c | 10 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | [O ii] 3726, [O ii] 3729, [O iii] 4959, [O iii] 5007, [N ii] 6548 |
|  |  |  |  |  |  | H $\alpha$, [N ii] 6584, [S ii] 6717, [S ii] 6731 |
| mock_snr010_d | 10 | 0.1 | 8.8 | 7.1 | 0.1 | C ii] 2324, [O ii] 3726, [O ii] 3729, [Ne iii] 3869, [S ii] 4069 |
|  |  |  |  |  |  | H $\gamma$, [O iii] 4363, He i 4471, [O iii] 4959, [O iii] 5007 |
| mock_snr010_e | 10 | 0.1 | 8.8 | 7.1 | 0.1 | [O ii] 3726, [O ii] 3729, [O iii] 4959, [O iii] 5007 |
| mock_snr020_a<sup>†</sup> | 20 | -$\infty$ | 8.8 | 7.1 | 0.1 | same as mock_snr010_a |
| mock_snr020_b<sup>†</sup> | 20 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | same as mock_snr010_b |
| mock_snr020_c<sup>†</sup> | 20 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | same as mock_snr010_c |
| mock_snr020_d<sup>†</sup> | 20 | 0.1 | 8.8 | 7.1 | 0.1 | same as mock_snr010_d |
| mock_snr020_e<sup>†</sup> | 20 | 0.1 | 8.8 | 7.1 | 0.1 | same as mock_snr010_e |
| mock_snr003_a<sup>†</sup> | 3 | -$\infty$ | 8.8 | 7.1 | 0.1 | same as mock_snr010_a |
| mock_snr003_b<sup>†</sup> | 3 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | same as mock_snr010_b |
| mock_snr003_c<sup>†</sup> | 3 | 0.1<sup>‡</sup> | 8.8 | 7.1 | 0.1 | same as mock_snr010_c |
| mock_snr003_d<sup>†</sup> | 3 | 0.1 | 8.8 | 7.1 | 0.1 | same as mock_snr010_d |
| mock_snr003_e<sup>†</sup> | 3 | 0.1 | 8.8 | 7.1 | 0.1 | same as mock_snr010_e |
| <sup>a</sup> The signal-to-noise ratio of the emission lines defined as the ratio of emission line flux to its uncertainty. |  |  |  |  |  |  |
| <sup>b</sup> The logarithm of the systematic fractional error in the emission line flux predicted by the photoionisation model grid. This determines the amount of model error. |  |  |  |  |  |  |
| <sup>c</sup> The metallicity expressed in terms of the oxygen abundance ([Maiolino & Mannucci, 2019](#ref-40)). |  |  |  |  |  |  |
| <sup>d</sup> The logarithm of the ionisation parameter, which is defined as the ratio of ionising photon number flux (the number of ionising photon impinging a unit area per unit time) to particle (atom + ion) number density. See text for more details. |  |  |  |  |  |  |
| <sup>e</sup> The colour excess for the emission lines. |  |  |  |  |  |  |
| <sup>f</sup> The wavelength tags are quoted as those given in IZI. The H ${\beta}$ line is always included by default since all line fluxes are normalised by the H ${\beta}$ flux in the photoionisation model grid. The auroral lines ([Peimbert et al., 2017](#ref-48); [Pérez-Montero, 2017](#ref-51); [Maiolino & Mannucci, 2019](#ref-40)) are underlined. |  |  |  |  |  |  |
| <sup>†</sup> The specification is the same with the corresponding ‘snr010’ case, except for the SNR; for example, the specifications for ‘mock_snr010_a’ and ‘mock_snr020_a’ are the same except for the SNR. The corner plots for the ‘snr020’ and ’snr003’ cases are given as online supplementary figures. |  |  |  |  |  |  |
| <sup>‡</sup> The parameter $\text{log}\,\epsilon$ for H ${\alpha}$ was set as 0.01 following [Mingozzi et al. (2020)](#ref-42) (see the text). |  |  |  |  |  |  |

To check the reliability of the parameter estimates of IZI, we ran IZI on several mock datasets with known parameter estimates. Those mock datasets were generated by IZI under different model configurations. Table 1 shows the designed mock data configurations. All parameter recovery tests used the photoionisation model grid of [Dopita et al. (2013)](#ref-17) with the Maxwell-Boltzmann electron energy distribution ($\kappa=\infty$), the model grid used in the MaNGA data analysis of [Mingozzi et al. (2020)](#ref-42). We varied the signal-to-noise ratio (SNR) value and the systematic fractional flux error of the model ($\text{log}\,\epsilon$, Eq. (3)) to examine how they affect the parameter recovery of IZI. The SNR values in Table 1 are the ratios of the emission line flux to its uncertainty for each line. We selected the values of the three model parameters as follows: [gas metallicity $12+\text{log\,(O/H)}$, ionisation parameter $\text{log}\,q$, nebular emission-line colour excess $E(B-V)$] = (8.8, 7.1, 0.1). The values for $12+\text{log\,(O/H)}$ and $\text{log}\,q$ were adopted considering the estimates of [Mingozzi et al. (2020)](#ref-42) for their MaNGA data of local ($z<0.08$) star-forming galaxies. The low $E(B-V)$ of 0.1 was deliberately selected to check the possibility of $E(B-V)$ overestimation. The combinations of the modelled emission lines were also varied to represent different datasets.

**Table 2:** Adopted priors for the parameter recovery tests

| Parameter | Prior distribution<sup>†</sup> |
| --- | --- |
| $12+\text{log\,(O/H)}$ | Uniform; (7.39, 9.39)<sup>a</sup> |
| $\text{log}\,q$ | Uniform; (6.50, 8.50)<sup>a</sup> |
| $E(B-V)$ | Uniform; (0.0, 1.0) |
| <sup>†</sup> We followed the priors [Mingozzi et al. (2020)](#ref-42) used when applying IZI to their MaNGA data with a uniform $\text{log}\,q$ prior. |  |
| <sup>a</sup> This corresponds to the full range of the adopted photoionisation model grid of [Dopita et al. (2013)](#ref-17). |  |

With the mock data ready, we performed a Bayesian parameter estimation on the mock data using IZI. The prior was set to be uniform on the allowed parameter range (Table 2). For more flexible analysis, we wrote our own scripts using functions and information provided by IZI. This script was written as a Jupyter notebook and was shared online including instructions (see the section ‘Data Availability’). We confirmed that our script and IZI returned consistent results for the same mock data. Our script additionally includes a procedure for monitoring the MCMC sampling convergence, which enables us to assess how close the obtained samples are to the target posterior. We considered the MCMC sampling to have converged enough when the sampling generated a suitable number of independent samples. The number of independent samples was estimated by the quantity called effective sample size (ESS), and we stopped the MCMC sampling when all parameters achieved ESSs of $>$ 2,000. The quantity ESS is defined as N/$\tau_{\text{int}}$, where N and $\tau_{\text{int}}$ represent the sample length and integrated autocorrelation time, respectively ([Sharma, 2017](#ref-53)). The integrated autocorrelation time ($\tau_{\text{int}}$) is expressed as follows:

$$
\tau_{\text{int}}=\sum^{\infty}_{t=-\infty}\rho_{xx}(t)\text{, where }\rho_{xx}(t)=\frac{\mathbb{E}[(x_{i}-\bar{x})(x_{i+t}-\bar{x})]}{\mathbb{E}[(x_{i}-\bar{x})^{2}]}, \tag{4}
$$

where $\rho_{xx}$ represents the autocorrelation function for the sequence $\{x_{i}\}$, $t$ denotes the time difference—or distance—between two points in the sequence $\{x_{i}\}$, $\bar{x}$ represents the mean of the sequence $\{x_{i}\}$, and $\mathbb{E}\left[\cdot\right]$ denotes the expectation value. We excluded the samples in the ‘burn-in’ phase when monitoring the convergence and performing the parameter estimation. The readers may refer to [Shinn (2020)](#ref-55) and [Shinn (2022)](#ref-56) for more details on our MCMC sampling.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f1.png)

**Figure 1:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr100’ (see Table 1). Six panels in the lower-left corner show the corner plots of the Markov chain Monte Carlo (MCMC) sampling results, demonstrating the correlations among the model parameters and their marginal distributions. Solid red lines represent input values used to generate the mock data. One vertical dashed and four vertical dotted lines indicate the median, 1-$\sigma$ (68 %) and 2-$\sigma$ (95 %) credible intervals, respectively. The panel in the upper-right corner shows the evolution of $\tau_{\text{int}}$. We plot two straight lines (dot-dashed and dotted) for convergence diagnosis, corresponding to effective sample sizes (ESSs) of 1000 and 2000, respectively. The title at the top of the figure indicates the following—snr###: signal-to-noise ratio of the mock data and BurnIn####: burn-in iterations excluded before plotting.

First, we created mock data to inspect how IZI pinpoints the three input parameter values of $12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$. We excluded the model error ($\text{log}\,\epsilon$ $=-\infty$, i.e., $\epsilon=0$), set a significantly high SNR of 100, and included all emission lines in the model grid; we selected this SNR of 100 considering the typical SNR’s higher end for the emission lines of local star-forming galaxies observed in the MaNGA survey ([Mingozzi et al., 2020](#ref-42)). This mock data are denoted as ‘mock_snr100’ (see Table 1), and Fig. 1 shows the result of the parameter recovery test. As shown in Fig. 1, IZI recovers the input parameter values used to generate the corresponding mock data well. The correlation panels (off-diagonal panels of the corner plot) show rectangular distributions. This is because the posterior is dominated by one model grid cell as designed, due to the minimal uncertainty term in the likelihood (Eq. (3)).

![Figure](https://arxiv.org/html/2506.13124v1/fig/f2.png)

**Figure 2:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr010_a’ (see Table 1). The figure description is otherwise the same as that for Fig. 1. The plots for the ‘snr020’ and ‘snr003’ cases are given as online supplementary figures.

Second, we created the same mock data as ‘mock_snr100’ except for a smaller SNR of 10 instead of 100, which is called ‘mock_snr010_a’ (see Table 1). We selected this SNR of 10 considering the typical SNR’s lower end for the emission lines of local star-forming galaxies observed in the MaNGA survey ([Mingozzi et al., 2020](#ref-42)). Fig. 2 shows the result of the parameter recovery test. As shown in Fig. 2, IZI recovers the input parameter values within the 1-$\sigma$ credible interval well. The distributions seen in the correlation panels have a more diffuse shape than those of ‘mock_snr100’, which is natural because the mock data ‘mock_snr010_a’ has a lower SNR. They also show that the three model parameters are not independent: the parameters $12+\text{log\,(O/H)}$ and $\text{log}\,q$ show a positive correlation, while the other two pairs show negative correlations.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f3.png)

**Figure 3:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr010_b’ (see Table 1). The figure description is otherwise the same as that for Fig. 1. The plots for the ‘snr020’ and ‘snr003’ cases are given as online supplementary figures.

Third, we created the same mock data as ‘mock_snr010_a’ except for including the model error to examine its impact on the parameter recovery of IZI. As in [Mingozzi et al. (2020)](#ref-42), we included a model error of 0.1 dex ($\text{log}\,\epsilon$ = 0.1, i.e., $\epsilon=10^{0.1}$) for all emission lines except for H ${\alpha}$, for which a model error of 0.01 dex was applied. This mock data is called ‘mock_snr010_b’ (see Table 1), and Fig. 3 shows the result of the parameter recovery test. The marginalised one-dimensional probability density functions (PDFs) show that $\text{log}\,q$ is overestimated by approximately 1-$\sigma$, while $12+\text{log\,(O/H)}$ and $E(B-V)$ recover the input values within 1-$\sigma$. Each correlation panel shows a distribution with two separate peaks. These results indicate that the posterior is severely deformed by the inclusion of model error compared to the ‘mock_snr010_a’ case.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f4.png)

**Figure 4:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr010_c’ (see Table 1). The figure description is otherwise the same as that for Fig. 1. The plots for the ‘snr020’ and ‘snr003’ cases are given as online supplementary figures.

Fourth, we created the same mock data as ‘mock_snr010_b’ except for the number of modelled emission lines. We called this mock data ‘mock_snr010_c’ and narrowed down the modelled emission lines as seen in Table 1. This mock data configuration is the same as that used by [Mingozzi et al. (2020)](#ref-42) to analyse MaNGA data of local star-forming galaxies with uniform priors. Fig. 4 shows the results of the parameter recovery test. The marginalised PDFs indicate that $E(B-V)$ is overestimated by approximately 1-$\sigma$, while $12+\text{log\,(O/H)}$ and $\text{log}\,q$ recover the input values within 1-$\sigma$. Each correlation panel does not show two separate peaks as prominently as can be seen in the ‘mock_snr010_b’ results (Fig. 3). This seems to be due to the smaller number of emission lines used for parameter estimation, which gives looser constraints on the parameters. The positive and negative correlations between $12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$ are the same as those in the ‘mock_snr010_a’ results (Fig. 2).

![Figure](https://arxiv.org/html/2506.13124v1/fig/f5.png)

**Figure 5:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr010_d’ (see Table 1). The figure description is otherwise the same as that for Fig. 1. The plots for the ‘snr020’ and ‘snr003’ cases are given as online supplementary figures.

Fifth, we created another variation of ‘mock_snr010_b’ by selecting a different set of emission lines that could be observed in optical for distant galaxies of redshift $z\loa 0.6$, where the H ${\alpha}$ emission line falls outside the typical optical wavelength coverage, for example $\sim 4,000-8,000$ Å, but the [O iii] $\lambda$5007 line does not. We called this mock data ‘mock_snr010_d’ and selected the modelled emission lines as seen in Table 1. The input metallicity of $12+\text{log\,(O/H)}$ = 8.8 for the mock data does not seem to be unrealistic, considering the metallicity of star-forming galaxies at $z\sim 0.6$ ([Lilly et al., 2003](#ref-36); [Kobulnicky & Kewley, 2004](#ref-33)). Fig. 5 shows the results of the parameter recovery test. The marginalised PDFs show that $\text{log}\,q$ is underestimated by more than 1-$\sigma$, while the input values for $12+\text{log\,(O/H)}$ and $E(B-V)$ are recovered within 1-$\sigma$. The pair $12+\text{log\,(O/H)}$ and $\text{log}\,q$ shows a positive correlation, while the other two pairs show almost no correlation.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f6.png)

**Figure 6:** Posterior distribution and evolution of the integrated autocorrelation times ($\tau_{\text{int}}$) for the mock data ‘mock_snr010_e’ (see Table 1). The figure description is otherwise the same as that for Fig. 1. The plots for the ‘snr020’ and ‘snr003’ cases are given as online supplementary figures.

Lastly, we created another variation of ‘mock_snr010_b’ by selecting the emission lines used for the strong line diagnostics R23 $\equiv(\text{[\text{O\,{ii}}]}\,\lambda 3726+\text{[\text{O\,{ii}}]}\,\lambda 3729+\text{[\text{O\,{iii}}]}\,\lambda 4959+\text{[\text{O\,{iii}}]}\,\lambda 5007)/\text{H}\,\beta$ ([Maiolino & Mannucci 2019](#ref-40)). We called this mock data ‘mock_snr010_e’, and Fig. 6 shows the results of the parameter recovery test. The marginalised PDFs indicate that $E(B-V)$ is overestimated by approximately 1-$\sigma$, while $12+\text{log\,(O/H)}$ and $\text{log}\,q$ recover the input values within 1-$\sigma$. The PDFs also have monotonic distributions and wider 1-$\sigma$ credible intervals than those of previous mock datasets. The correlation panels show diffuse two-dimensional distributions and no signs of strong positive or negative correlations. These posterior features, distinctive to other mock-data cases, seem to be caused by the smallest number of emission lines used for the analysis.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f7.png)

**Figure 7:** Comparison between the parameter posterior distributions of the SNR=10 and SNR=20 cases. The abscissas represent the mock data configuration name (see Table 1), and the ordinates represent the model parameters. The shadings differ for different signal-to-noise ratios (SNRs) used to create the mock data (see Table 1). Horizontal black dashed and dotted lines indicate the median and quartile of the distribution, respectively. The horizontal red lines indicate the input values of the parameters used to create the mock data. The cumulative percentage at the input values, that is, $P(y\leq y_{\textrm{in}})$, is denoted on the horizontal red lines to show how well the posterior recovers the input values. The number is indicated in magenta when the input value falls within the 1-$\sigma$ credible interval, that is, $15.865<P(y\leq y_{\textrm{in}})<84.135$.

![Figure](https://arxiv.org/html/2506.13124v1/fig/f8.png)

**Figure 8:** Comparison between the parameter posterior distributions of the SNR=10 and SNR=3 cases. The figure description is otherwise the same as that for Fig. 7.

Additionally, we extended the above analyses by changing the SNR of the mock data from 10 to 20 and 3 to check how the SNR affects the parameter recovery of IZI. Figs. 7 and 8 summarise the comparison of the SNR = 10 case to the SNR = 20 and SNR = 3 cases, respectively[^2]. As the symmetric (left-right) shape of the marginalised PDFs shown in Fig. 7 indicates, the SNR = 10 and SNR = 20 cases recover the input values in a similar manner when the model error is included ($\text{log}\,\epsilon$ = 0.1), that is, for the four mock data ‘mock_snr###_[b-e]’. By contrast, the two cases show different marginalised PDFs when the model error is excluded ($\text{log}\,\epsilon$ = -$\infty$, i.e., $\epsilon=0$), that is, for the mock data ‘mock_snr###_a’. These facts mean that the model error dominates the data error for both the SNR = 10 and SNR = 20 cases if the model error is included. Fig. 7 also demonstrates that IZI does not recover one input value within the 1-$\sigma$ credible interval when the model error is included, that is, for ‘mock_snr###_[b-e]’. The comparison plot of the SNR = 10 and SNR =3 cases (Fig. 8) has approximately the same characteristics as those of the SNR = 10 and SNR =20 cases (Fig. 7). When the model error is excluded (‘mock_snr###_a’), the PDFs of the SNR = 3 case show a wider width than that of the SNR = 10 case, which is due to its lower SNR. When the model error is included (‘mock_snr###_[b-e]’), the PDFs of the SNR = 3 cases become slightly wider than that of the SNR = 10 case, but the symmetric (left-right) shape of the PDFs still remains in Fig. 8; due to this broadening, $\text{log}\,q$ recovers the input parameter values within the 1-$\sigma$ credible interval in the ‘mock_snr003_b’ case, being different from the ‘mock_snr010_b’ and ‘mock_snr020_b’ cases. The symmetry seen in Fig. 8 indicates that the model error is still dominant in determining the width of PDFs even when the SNR is as low as 3.

[^2]: The corner plots for the SNR = 20 and SNR = 3 cases are available in the online supplementary data (see the ‘Supporting Information’ section).

## 4 Discussion

### 4.1 Parameter Recovery Test Results

The corner plots of the three mock data (‘mock_snr100’, ‘mock_snr010_a’ and ‘mock_snr010_b’; Figs. 1-3) clearly show how the model error changes the posterior’s shape and hinders correct parameter estimation. When the model error is not included in the likelihood (see Figs. 1 and 2), the posterior recovers the input parameter values well; it has the highest probability around the input values of $12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$ and spreads slightly as the SNR decreases. By contrast, the posterior is transformed to a completely different shape when the model error is included in the likelihood (see Figs. 2 and 3). As a result, the ionisation parameter ($\text{log}\,q$) is overestimated by up to 1-$\sigma$ ($\sim$ 0.4 dex). This overestimation is more interesting when considering that the three mock datasets use all emission lines provided in the model grid of [Dopita et al. (2013)](#ref-17) (Table 1). This means that overestimation is inevitable even when all possible emission line information is used.

The mock data ‘mock_snr010_c’ uses a smaller number of emission lines than that of ‘mock_snr010_b’ (Table 1), but the line selection is the same as that used by [Mingozzi et al. (2020)](#ref-42) to analyse their MaNGA data of local star-forming galaxies. In this sense, we can regard ‘mock_snr010_c’ as a more realistic mock data. As shown in Fig. 4, the nebular emission-line colour excess ($E(B-V)$) is overestimated in this case. The overestimation is as large as 1-$\sigma$ ($\sim$ 0.2 mag). If we use this overestimated $E(B-V)$ for the line-flux correction, H ${\alpha}$ and [O ii] $\lambda$3727 (= [O ii] $\lambda$3726 + [O ii] $\lambda$3729) line fluxes are overestimated by a factor of $\sim$ 2 and $\sim$ 3, respectively; consequently, this can lead to the star-formation rate (SFR) overestimation by the same factors, since the SFR estimate linearly scales with the line luminosity ([Kennicutt, 1998](#ref-28); [Kennicutt & Evans, 2012](#ref-29)). [Mingozzi et al. (2020)](#ref-42) presented their MaNGA data results analysed under the same line selection as that for ‘mock_snr010_c’ and the same prior choice as shown in Table 2, although their presentation was for demonstration purposes[^3]. Taking into account our ‘mock_snr010_c’ test results, their estimate for $E(B-V)$ could be biased.

[^3]: [Mingozzi et al. (2020)](#ref-42) focused on the results of their MaNGA data analysis with the Gaussian prior on the ionisation parameter ($\text{log}\,q$). However, as discussed in Section 4.2, we found that this Gaussian prior setup needs to be handled carefully.

The mock data ‘mock_snr010_d’ represents a spectrum of distant galaxies at $z\loa 0.6$ that falls in optical wavelengths (Table 1). Its corner plot (Fig. 5) shows that the ionisation parameter ($\text{log}\,q$) is underestimated by more than 1-$\sigma$ ($\sim$ 0.4 dex). The metallicity ($12+\text{log\,(O/H)}$) and the colour excess ($E(B-V)$) are estimated within the 1-$\sigma$ credible interval, but they are marginal. These suggest that the IZI analysis results for distant ($z\loa 0.6$) galaxies could be biased.

The mock data ‘mock_snr010_e’ represents a case where only a few emission lines are detected (Table 1), and we selected the emission lines used in the strong line diagnostics R23 ([Maiolino & Mannucci 2019](#ref-40)). The corner plot (Fig. 6) shows the most unconstrained one-dimensional PDFs—none have a single-peaked shape; the mode of each PDF is located at either end of the plot range; and the 1-$\sigma$ credible intervals are the widest among all the results of the parameter recovery test. These properties seem to be due to the few emission lines used in the mock data. In particular, the colour excess ($E(B-V)$) is overestimated by up to 1-$\sigma$ ($\sim$ 0.3 mag) despite the wide width of its PDF. This $E(B-V)$ overestimate of 0.3 mag can lead to SFR overestimation by factors of 3 and 5 when using H ${\alpha}$ and [O ii] $\lambda$3727 emission lines, respectively ([Kennicutt, 1998](#ref-28); [Kennicutt & Evans, 2012](#ref-29)). These results indicate that IZI estimates from small number ($\sim 5$ or so) of emission lines could be significantly biased.

Figs. 7 and 8 present the posterior comparison of the SNR = 10 case to the SNR = 20 and SNR =3 cases, respectively. When the model error is included in the likelihood term (‘mock_snr###_[b-e]’), one model parameter does not recover the input parameter value within the 1-$\sigma$ credible interval, except for the ‘mock_snr003_b’ case. This indicates that we cannot rule out the possibility of biased parameter estimation of IZI when the model error is included. The PDFs are asymmetric (left-right) when the model error is not included (‘mock_snr###_a’), while they are almost symmetric when the model error is included (‘mock_snr###_[b-e]’, see Table 1). The symmetry becomes slightly weaker in Fig. 8, because the increased data error slightly widens the PDF width in the SNR = 3 case; however, the overall shape of the PDFs is similar to the SNR = 10 case. This symmetry means that the model error is significantly larger than the data error and is a dominant factor in determining the posterior’s shapes.

The above underestimation and overestimation examples are based on the parameter recovery test configurations we adopted (Table 1), and different estimation results will be obtained when using different configurations. Therefore, we should regard our parameter recovery test results as a guide for estimating the parameters with IZI. We also strongly recommend that IZI users run parameter recovery tests in the configuration suitable for their data to check the reliability of the IZI estimates. To facilitate the running of such parameter recovery tests, we have shared the Jupyter script used for our parameter recovery tests online with instructions (see the ‘Data Availability’ section).

We note three points related to our parameter recovery tests. First, the underestimation or overestimation might not affect some physical quantities in some cases. For instance, the radial metallicity gradient will not change if the metallicity is underestimated or overestimated by the same amount along the radial direction. Second, we found that NebulaBayes, a Bayesian analysis tool for the emission lines from photoionisation ([Thomas et al., 2018](#ref-60)), includes the same type of model error in the likelihood term as in IZI. Therefore, we recommend that users of NebulaBayes run parameter recovery tests before interpreting the NebulaBayes estimates, especially when studying the relationship between the model parameters ([Garner et al., 2025](#ref-23)), since even weakly biased estimates could result in a significant correlation between the model parameters. Third, the causes of the underestimation and overestimation presented here are the meeting of the following three factors: (i) the inclusion of model error in the likelihood term, (ii) substantial model error compared to the data error, and (iii) variation of model error along with the model parameters. This means that any parameter estimation satisfying these three conditions can underestimate or overestimate the parameters. Therefore, parameter recovery tests are beneficial, especially when model error is considered in parameter estimation.

#### 4.1.1 Auroral Lines, Original IZI, and Photoionisation Model

The auroral lines, the emission lines coming from high quantum levels, can play a crucial role in breaking degeneracies between model parameters since their excitation is sensitive to temperature ([Peimbert et al., 2017](#ref-48); [Maiolino & Mannucci, 2019](#ref-40)). Therefore, the biased parameter estimation could be caused by the absence of the auroral lines rather than the model error. We checked whether this is the case for the mock dataset ‘mock_snr010_c’, which does not include any auroral lines (see Table 1). We made another mock data configuration ‘mock_snr010_c_ep0’, which is the same as ‘mock_snr010_c’, except for $\text{log}\,\epsilon$ = $-\infty$ (no model error). IZI found the input values near the medians of its marginalised PDFs.[^4] This means that the biased parameter estimation seen for ‘mock_snr010_c’ is not due to the absence of auroral lines but to the model error. However, the absence of auroral lines could still be one of the causes of biased parameter estimation under other mock data configurations.

[^4]: We provide the corner plot for ‘mock_snr010_c_ep0’ as an online supplementary data.

As mentioned in Section 2, the original IZI of [Blanc et al. (2015)](#ref-5) is different from the modified IZI of [Mingozzi et al. (2020)](#ref-42) in two aspects: (1) the original IZI does not have the parameter $E(B-V)$ and (2) assumes the model error term $\epsilon$ of 0.1 dex for all emission lines. This difference could cause the original IZI to suffer from less or no biased parameter estimation. To test this possibility, we made other mock data configurations ‘mock_snr010_[b-e]_Blanc’, which are the same as ’mock_snr010_[b-e]’, except for the two aspects mentioned above, respectively. To mimic the absence of the parameter $E(B-V)$, we set the $E(B-V)$ prior to be uniform over a very narrow range around the input value, that is (0.099, 0.101). The results show that the parameters $12+\text{log\,(O/H)}$ and $\text{log}\,q$ are not always recovered within 1-$\sigma$.[^5] These results suggest that the original IZI of [Blanc et al. (2015)](#ref-5) is probably also not free from biased parameter estimation.

[^5]: We provide the corner plots for ‘mock_snr010_[b-e]_Blanc’ as an online supplementary data.

IZI returns its parameter estimates through the Bayesian parameter estimation framework. Basically, it compares the observed emission line ratios to the corresponding ratios from the precalculated photoionisation model grids in the likelihood term (Eq. (3)), and hence, its estimation accuracy depends on the accuracy of the photoionisation model. The inconsistency between the gas metallicity estimates from the photoionisation model method and other methods (the direct electron temperature method and metal recombination line method) is well known ([Kewley & Ellison, 2008](#ref-31); [Dopita et al., 2013](#ref-17); [Blanc et al., 2015](#ref-5); [Peimbert et al., 2017](#ref-48); [Maiolino & Mannucci, 2019](#ref-40)), and the inaccuracy of photoionisation models stems from various sources ([Peimbert et al., 2017](#ref-48); [Maiolino & Mannucci, 2019](#ref-40)); for example, the structural complexity of photoionised regions, such as density variations ([Méndez-Delgado et al., 2023](#ref-43), e.g.,), deposition of mechanical energy, cosmic rays, assumed abundance relation between N and O, and dust depletion. The amount of this inaccuracy is implemented with the parameter $\epsilon$ in IZI (Eq. (3)). If the accuracy of photoionisation models is improved, we can adopt a smaller $\epsilon$ and therefore obtain more accurate estimates with IZI.

### 4.2 Prior for Ionisation Parameter Based on the [S iii]/[S ii] ratio

For their MaNGA data analysis, [Mingozzi et al. (2020)](#ref-42) set a Gaussian prior on the ionisation parameter ($\text{log}\,q$) using the observed line fluxes and calibration equation obtained from the photoionisation model of [Diaz et al. (1991)](#ref-16), which is

$$
\mathrm{log}\,q=-1.68\times\mathrm{log}([\text{S\,{ii}}]/[\text{S\,{iii}}])+7.49, \tag{5}
$$

where [S ii]/[S iii] is the flux ratio of the corresponding emission lines, [S ii] $\lambda$6717, $\lambda$6731 and [S iii] $\lambda\lambda$9068, 9532. However, we believe that this prior setting needs to be reconsidered for two separate reasons.

First, there is a mismatch in the line flux terms that appears in Eq. (5). Eq. (5) was derived from the photoionisation model of [Diaz et al. (1991)](#ref-16), which does not include any treatment of dust attenuation. Therefore, the line flux ratio [S iii]/[S ii] in Eq. (5) should be the *dereddened, intrinsic* line fluxes; however, the *observed* line fluxes were used in [Mingozzi et al. (2020)](#ref-42). If we set the $\text{log}\,q$ prior properly using Eq. (5), the terms in the equation should be as follows,

$$
\mathrm{log}\,q=-1.68\,\times\,\mathrm{log}\left[\frac{k_{\mathrm{cor}}\left(\lambda_{[\text{S\,{ii}}]},\,E(B-V)\right)\times f_{\mathrm{obs}}\left([\text{S\,{ii}}]\right)}{k_{\mathrm{cor}}\left(\lambda_{[\text{S\,{iii}}]},\,E(B-V)\right)\times f_{\mathrm{obs}}\left([\text{S\,{iii}}]\right)}\right]\,+\,7.49, \tag{6}
$$

where $k_{\mathrm{cor}}$ is the dereddening factor, which depends on the wavelength of the emission line and colour excess $E(B-V)$, and $f_{\mathrm{obs}}$ is the observed emission line flux. In this prior setting, the $\text{log}\,q$ prior becomes dependent on another model parameter $E(B-V)$. This dependence could result in parameter estimates different from those reported by [Mingozzi et al. (2020)](#ref-42).

Second, the observed emission-line fluxes were used to set the $\text{log}\,q$ prior[^6], but this treatment violates Bayes’ theorem. In Bayes’ theorem, the data $D$ plays a role that updates the prior and leads to the posterior (see Eq. (1)). Therefore, a circular logic occurs if the prior depends on the data $D$, that is, the prior depends on itself: prior = $f_{0}(D)=f_{0}(f_{1}(\mathrm{posterior,prior}))$, where $f_{0}$ and $f_{1}$ are certain functions. However, this circular logic can be avoided by not using the same emission line in both the likelihood and prior, since many other emission line fluxes are available in [Mingozzi et al.](#ref-42)’s analyses. [Mingozzi et al. (2020)](#ref-42) ended up using $f_{\mathrm{obs}}\left([\text{S\,{ii}}]\right)$ in both the likelihood and prior by setting the $\text{log}\,q$ prior using $f_{\mathrm{obs}}\left([\text{S\,{ii}}]\right)$. Therefore, if $f_{\mathrm{obs}}\left([\text{S\,{ii}}]\right)$ is excluded from the likelihood when setting the $\text{log}\,q$ prior with Eq. (6), one can avoid violating Bayes’ theorem.

[^6]: A similar type of prior setting was used in the study by [Shinn (2022)](#ref-56). We also note here that there exists a method which uses the data $D$ for a prior setting. It is called ‘empirical Bayes’ ([Gelman et al., 2013](#ref-24)) and can be viewed as an approximation to the hierarchical Bayesian analysis.

We identify two issues relevant to the $\text{log}\,q$ prior setting (the mismatch of line flux terms and violation of Bayes’ theorem) and propose how to avoid them. We believe that IZI users will obtain more accurate estimates if they follow our remedies when using the observed emission line fluxes of [S ii] $\lambda$6717, $\lambda$6731 and [S iii] $\lambda\lambda$9068, 9532 for the $\text{log}\,q$ prior setting.

## 5 Conclusions

IZI ([Blanc et al., 2015](#ref-5); [Mingozzi et al., 2020](#ref-42)) is a widely used Bayesian analysis tool for emission lines from H ii regions and star-forming galaxies. Using photoionisation model grids, IZI returns the metallicity, ionisation parameter, and nebular emission-line colour excess estimates, expressed as $12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$, respectively. We noticed that IZI might underestimate or overestimate its parameters—$12+\text{log\,(O/H)}$, $\text{log}\,q$, and $E(B-V)$—judging from the results of [Shinn (2020)](#ref-55), and have studied the reliability of IZI estimates with the hope of fostering the appropriate use of IZI. We created several mock datasets with reasonable input parameter values, ran IZI on the mock datasets, and checked how well IZI recovers the input parameter values.

Our test results show that IZI underestimates or overestimates parameters by approximately 1-$\sigma$ or more for the mock datasets designed for realistic observations when the model error is included (‘mock_snr###_[c-e]’, see Figs. 7-8). This issue arose even when we used all the emission lines provided by the photoionisation model grid (‘mock_snr010_b’ and ‘mock_snr020_b’, see Fig. 7 and Table 1). The error of the predicted line flux given by the photoionisation model grids, that is, the model error, dominates the data error for all cases of SNR = 3, 10, and 20. These results indicate that IZI can underestimate or overestimate the model parameters when applied to real observational data. Therefore, we strongly recommend that IZI users run parameter recovery tests tailored to their data, such as in Figs. 4-6, before interpreting their IZI results. To make this easier and encourage the appropriate use of IZI in the community, we have shared our Jupyter script used for the parameter recovery tests, including instructions (see the ‘Data Availability’ section).

The cause of the underestimation or overestimation of IZI was the meeting of the following three factors: (i) the inclusion of the model error in the likelihood term, (ii) substantial size of the model error, and (iii) dependence of the model error on the model parameters. We note that any parameter estimations where the likelihood includes the IZI-type model errors can underestimate or overestimate parameters in the same manner as IZI. In this sense, NebulaBayes, another Bayesian analysis tool for the emission lines from photoionisation ([Thomas et al., 2018](#ref-60)), could suffer from biased parameter estimation, and we recommend that NebulaBayes users run parameter recovery tests. We also note that the $\text{log}\,q$ prior setting using the observed line ratio [S iii]/[S ii] has two issues (the mismatch of line flux terms and violation of Bayes’ theorem) and suggest a way to avoid these issues (Section 4.2).

We believe that IZI users will have more accuracy and reliability in the IZI parameter estimates if they use IZI in light of the findings of this study.

## Acknowledgements

The authors appreciate the comments from the anonymous referee, which significantly improved the manuscript. J-HS is thankful to Min-Su Shin for valuable discussions on the Bayesian analysis. J-HS and KO were supported by the Korea Astronomy and Space Science Institute under the R&D programme (Project No. 2025-1-831-01), supervised by the Korea AeroSpace Administration. RS acknowledges financial support from FONDECYT Regular 2023 project No. 1230441 and ANID - MILENIO NCN2024_112 - MINGAL (Millennium Nucleus for GALaxies). KO acknowledges support from the National Research Foundation of Korea (NRF) grant funded by the Korea government (MSIT) (RS-2025-00553982).

## Data Availability

The Jupyter script for parameter recovery tests with IZI can be downloaded from https://data.kasi.re.kr/vo/Stat_Reanal/.

## References

- Allen et al. (2008) Allen M. G., Groves B. A., Dopita M. A., Sutherland R. S., Kewley L. J., 2008, ApJS, 178, 20
- Aller (1954) Aller L. H., 1954, ApJ, 120, 401
- Barrera-Ballesteros et al. (2017) Barrera-Ballesteros J. K., Sánchez S. F., Heckman T., Blanc G. A., MaNGA Team 2017, ApJ, 844, 80
- Bell et al. (2004) Bell E. F., et al., 2004, ApJ, 608, 752
- Blanc et al. (2015) Blanc G. A., Kewley L., Vogt F. P. A., Dopita M. A., 2015, ApJ, 798, 99
- Block et al. (2002) Block D. L., Bournaud F., Combes F., Puerari I., Buta R., 2002, A&A, 394, L35
- Brinchmann et al. (1998) Brinchmann J., et al., 1998, ApJ, 499, 112
- Byler et al. (2017) Byler N., Dalcanton J. J., Conroy C., Johnson B. D., 2017, ApJ, 840, 44
- Calzetti et al. (2000) Calzetti D., Armus L., Bohlin R. C., Kinney A. L., Koornneef J., Storchi-Bergmann T., 2000, ApJ, 533, 682
- Chilingarian et al. (2017) Chilingarian I. V., Zolotukhin I. Y., Katkov I. Y., Melchior A.-L., Rubtsov E. V., Grishin K. A., 2017, ApJS, 228, 14
- Congiu et al. (2023) Congiu E., et al., 2023, A&A, 672, A148
- Conroy (2013) Conroy C., 2013, ARA&A, 51, 393
- Conselice (2014) Conselice C. J., 2014, ARA&A, 52, 291
- Conselice et al. (2003) Conselice C. J., Bershady M. A., Dickinson M., Papovich C., 2003, AJ, 126, 1183
- De Vis et al. (2019) De Vis P., et al., 2019, A&A, 623, A5
- Diaz et al. (1991) Diaz A. I., Terlevich E., Vilchez J. M., Pagel B. E. J., Edmunds M. G., 1991, MNRAS, 253, 245
- Dopita et al. (2013) Dopita M. A., Sutherland R. S., Nicholls D. C., Kewley L. J., Vogt F. P. A., 2013, ApJS, 208, 10
- Eldridge & Stanway (2022) Eldridge J. J., Stanway E. R., 2022, ARA&A, 60, 455
- Ferland et al. (1998) Ferland G. J., Korista K. T., Verner D. A., Ferguson J. W., Kingdon J. B., Verner E. M., 1998, PASP, 110, 761
- Ferland et al. (2017) Ferland G. J., et al., 2017, RMxAA, 53, 385
- Foreman-Mackey et al. (2013) Foreman-Mackey D., Hogg D. W., Lang D., Goodman J., 2013, PASP, 125, 306
- Foreman-Mackey et al. (2019) Foreman-Mackey D., et al., 2019, JOSS, 4, 1864
- Garner et al. (2025) Garner R., Kennicutt R., Rousseau-Nepton L., Olivier G. M., Fernández-Arenas D., Robert C., Martin R. P., Amram P., 2025, ApJ, 978, 70
- Gelman et al. (2013) Gelman A., Carlin J. B., Stern H. S., Dunson D. B., Vehtari A., Rubin D. B., 2013, Bayesian Data Analysis, Third Edition (Chapman & Hall/CRC Texts in Statistical Science). Chapman and Hall/CRC
- Ho et al. (2017) Ho I. T., et al., 2017, ApJ, 846, 39
- Hogg & Foreman-Mackey (2018) Hogg D. W., Foreman-Mackey D., 2018, ApJS, 236, 11
- Jung et al. (2024) Jung I., et al., 2024, ApJ, 967, 73
- Kennicutt (1998) Kennicutt Jr. R. C., 1998, ARA&A, 36, 189
- Kennicutt & Evans (2012) Kennicutt R. C., Evans N. J., 2012, ARA&A, 50, 531
- Kewley & Dopita (2002) Kewley L. J., Dopita M. A., 2002, ApJS, 142, 35
- Kewley & Ellison (2008) Kewley L. J., Ellison S. L., 2008, ApJ, 681, 1183
- Klessen & Glover (2023) Klessen R. S., Glover S. C. O., 2023, ARA&A, 61, 65
- Kobulnicky & Kewley (2004) Kobulnicky H. A., Kewley L. J., 2004, ApJ, 617, 240
- Kreckel et al. (2019) Kreckel K., et al., 2019, ApJ, 887, 80
- Levesque et al. (2010) Levesque E. M., Kewley L. J., Larson K. L., 2010, AJ, 139, 712
- Lilly et al. (2003) Lilly S. J., Carollo C. M., Stockton A. N., 2003, ApJ, 597, 730
- Lotz et al. (2008) Lotz J. M., et al., 2008, ApJ, 672, 177
- Lotz et al. (2011) Lotz J. M., Jonsson P., Cox T. J., Croton D., Primack J. R., Somerville R. S., Stewart K., 2011, ApJ, 742, 103
- Madau & Dickinson (2014) Madau P., Dickinson M., 2014, ARA&A, 52, 415
- Maiolino & Mannucci (2019) Maiolino R., Mannucci F., 2019, A&ARv, 27, 3
- McKee & Ostriker (2007) McKee C. F., Ostriker E. C., 2007, ARA&A, 45, 565
- Mingozzi et al. (2020) Mingozzi M., et al., 2020, A&A, 636, A42
- Méndez-Delgado et al. (2023) Méndez-Delgado J. E., et al., 2023, MNRAS, 523, 2952
- Nomoto et al. (2013) Nomoto K., Kobayashi C., Tominaga N., 2013, ARA&A, 51, 457
- Osterbrock & Ferland (2005) Osterbrock D. E., Ferland G. J., 2005, Astrophysics of Gaseous Nebulae and Active Galactic Nuclei, 2nd edn. University Science Books, U.S.
- Papovich et al. (2011) Papovich C., Finkelstein S. L., Ferguson H. C., Lotz J. M., Giavalisco M., 2011, MNRAS, 412, 1123
- Peimbert (1967) Peimbert M., 1967, ApJ, 150, 825
- Peimbert et al. (2017) Peimbert M., Peimbert A., Delgado-Inglada G., 2017, PASP, 129, 082001
- Puls et al. (2008) Puls J., Vink J. S., Najarro F., 2008, A&ARv, 16, 209
- Pérez-Montero (2014) Pérez-Montero E., 2014, MNRAS, 441, 2663
- Pérez-Montero (2017) Pérez-Montero E., 2017, PASP, 129, 043001
- Sancisi et al. (2008) Sancisi R., Fraternali F., Oosterloo T., van der Hulst T., 2008, A&ARv, 15, 189
- Sharma (2017) Sharma S., 2017, ARA&A, 55, 213
- Shields (1990) Shields G. A., 1990, ARA&A, 28, 525
- Shinn (2020) Shinn J.-H., 2020, MNRAS, 499, 1073
- Shinn (2022) Shinn J.-H., 2022, MNRAS, 517, 474
- Sivia & Skilling (2006) Sivia D., Skilling J., 2006, Data Analysis: A Bayesian Tutorial. Oxford University Press
- Sutherland & Dopita (1993) Sutherland R. S., Dopita M. A., 1993, ApJS, 88, 253
- Tacconi et al. (2008) Tacconi L. J., et al., 2008, ApJ, 680, 246
- Thomas et al. (2018) Thomas A. D., Dopita M. A., Kewley L. J., Groves B. A., Sutherland R. S., Hopkins A. M., Blanc G. A., 2018, ApJ, 856, 89
- Whitaker et al. (2011) Whitaker K. E., et al., 2011, ApJ, 735, 86
- Xu et al. (2022) Xu H., et al., 2022, Nature, 609, 685
- Yorke (1986) Yorke H. W., 1986, ARA&A, 24, 49
- Zhang et al. (2017) Zhang K., et al., 2017, MNRAS, 466, 3217
- Zinnecker & Yorke (2007) Zinnecker H., Yorke H. W., 2007, ARA&A, 45, 481
- von Toussaint (2011) von Toussaint U., 2011, RvMP, 83, 943