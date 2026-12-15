# Deep neural network Models trained with a fixed Random classifier transfer better across domains

## Abstract

The recently discovered Neural collapse (NC) phenomenon states that the last-layer weights of Deep Neural Networks (DNN), converge to the so-called *Equiangular Tight Frame (ETF)* simplex, at the terminal phase of their training. This ETF geometry is equivalent to vanishing within-class variability of the last layer activations. Inspired by NC properties, we explore in this paper the transferability of DNN models trained with their last layer weight fixed according to ETF. This enforces class separation by eliminating class covariance information, effectively providing implicit regularization. We show that DNN models trained with such a fixed classifier significantly improve transfer performance, particularly on out-of-domain datasets. On a broad range of fine-grained image classification datasets, our approach outperforms $i)$ baseline methods that do not perform any covariance regularization (up to $22\%$), as well as $ii)$ methods that explicitly whiten covariance of activations throughout training (up to $19\%$). Our findings suggest that DNNs trained with fixed ETF classifiers offer a powerful mechanism for improving transfer learning across domains.

###### Index Terms:

Transfer learning, Neural Collapse, Random Projections, Deep Learning Models.

## 1 Introduction

Deep neural networks (DNNs) have revolutionized machine learning and pattern recognition tasks by providing highly expressive feature extractors. Recent trends in training DNN models involve the use of fixed classifiers[[1](#ref-1), [2](#ref-2), [3](#ref-3)] instead of traditional trainable linear layers on top of features extracted from the last layer of the DNNs. This approach is inspired by the Neural Collapse (NC) phenomenon [[4](#ref-4), [5](#ref-5)], which occurs during the late stages of model training. NC reveals that features obtained from the last layer of the network converge to class means with their within-class variability collapsing to zero and forming the so-called Equiangular Tight Frame (ETF) geometry; the last-layer linear classifiers are perfectly matched with their class activation means, resulting in classifiers with ETF geometry.

![Figure](https://arxiv.org/html/2402.18614v1/overview.png)

**Figure 1:** DNN models pretrained on a source domain $S$ with a classifier following the ETF geometry implicitly minimize class features variability. This translates into increased transferability to out-of-distribution target domains $T$.

In this paper, we explore the transferability of training DNN models with fixed classifiers following an ETF geometry. The ETF structure implicitly enforces negligible within-class variability of features, thus enhancing cluster separability which in turn, significantly improves transfer performance. Our experiments focus on evaluating these models on various fine-grained image classification datasets, and especially on out-of-domain scenarios. Our contributions can be summarized as follows:

1. Through the use of existing results in Random Matrix Theory (RMT), we establish that the utilization of a linear random projector adheres to ETF classifiers properties, leading to a feature kernel with minimal class covariance.
2. We then empirically show that DNNs trained with fixed ETF classifiers lead to enhanced transfer performance on a range of fine-grained image classification datasets, especially on those with important domain shifts with respect to the source dataset (see Figure 1).
3. We compare and show superior performance of our approach with baseline methods that train the linear classifier from scratch (*no covariance minimization*), as well as methods such as SW (Switchable Whitening) [[6](#ref-6)], that explicitly perform features covariance whitening during training.

**Notations.** Vectors (matrices) are denoted by lowercase (uppercase) boldface letters. $\left\{{\bf v}_{a}\right\}_{a=1}^{n}$ is the column vector ${\bf v}$ with (scalar or vector) entries ${\bf v}_{a}$ and $\left\{{\bf V}_{ab}\right\}_{a,b=1}^{n}$ is the matrix ${\bf V}$ with (scalar or matrix) entries ${\bf V}_{ab}$. The vector ${\bf 1}\in\mathbb{R}^{n}$ stands for the column vector filled with ones. The vector ${\bf j}_{a}$ is the canonical vector of class $\mathcal{C}_{a}$ defined by $({\bf j}_{a})_{i}=\delta_{{\bf x}_{i}\in\mathcal{C}_{a}}$ and ${\bf J}=[{\bf j}_{1},\ldots,{\bf j}_{K}]\in\{0,1\}^{N\times K}$.

## 2 Related work

The NC phenomenon, as illuminated by recent research [[4](#ref-4), [7](#ref-7), [8](#ref-8)], sheds light on the evolving behavior of features in DNN models during the late stages of training. It posits that more expressive models possess the capability to selectively discard class-covariance. Building upon the insights from NC, recent contributions [[2](#ref-2), [3](#ref-3)] have harnessed the properties of NC by utilizing fixed random classifiers to train backbone models. These models are designed to generate features that align with the geometric structure of the fixed random classifier. Notably, these studies have demonstrated improved performance, particularly when dealing with training data exhibiting inherent class imbalance. In this paper, we go further by showcasing that models equipped with this mechanism also exhibit significant enhanced transferability, especially when faced with out-of-distribution target data. This remarkable improvement in transferability can be attributed to the trivial separation of features per class, achieved by eliminating class covariances during training.

In contrast to numerous methods that explicitly whiten features covariances (enforce covariance matrix to be close to the identity matrix) during training using dedicated loss functions [[6](#ref-6)], our approach focuses on enforcing negligeable within-class variability, throughout training. Whitening operations discard the variability between all features within a batch, while the use of fixed ETF classifier adhere to the properties of NC by implicitly discarding *within-class features variability*.

Our work bridges the application of fixed ETF classifiers with the use of Random Projection (RP) classifiers. Random Matrix Theory has proven invaluable for analyzing the behavior of various machine learning methods, in particular RP [[9](#ref-9)]. In a related study [[10](#ref-10)], kernels obtained from random projectors with generic activation functions were analyzed. However, this study operates under the Gaussian Mixture Model (GMM) assumption, aiming to achieve "non-trivial" separation based on class means and class covariances. We establish that the utilization of a linear random projector adheres to ETF classifiers properties, leading to a feature kernel with minimal class covariance. This observation rationalizes the use of fixed random classifiers adhering to the ETF geometry, which can essentially be seen as a random projector with a linear activation function.

In summary, our study extends the potential of fixed ETF classifiers by showcasing their effectiveness in cross-domain transfer tasks. This research offers a perspective of the role played by fixed ETF classifiers in feature transformation and transfer learning, particularly when confronted with diverse data distributions.

## 3 Transfer Learning with Fixed ETF Classifiers

### 3.1 Linear random features exhibit minimal class covariance and thus achieve NC

In this section, we aim to establish the equivalence between the Neural Collapse (NC) phenomenon and the use of linear random features for enhancing classification robustness and generalization. Our goal is to elucidate the design of a random projector that transforms features learned by DNN models into a space where they are linearly separable.

To this end, we consider a classification task with $K$ classes $\{\mathcal{C}_{k}\}_{k=1}^{K}$, where $n$ training features $\{{\bf x}_{i}\in\mathbb{R}^{p}\}_{i=1}^{n}$ belong to one of the $K$ classes. Our objective is to demonstrate the design of a random projector that transforms these features into a space where they are linearly separable. These features are extracted from a pretrained DNN model, allowing us to model them using a Gaussian Mixture Model (GMM) as shown in previous works [[11](#ref-11)]. This means that $\{{\bf x}_{i}\}_{i=1}^{n}$ are independent vectors belonging to $\{\mathcal{C}_{k}\}_{k=1}^{K}$, such that ${\bf x}_{i}\in\mathcal{C}_{a}$ can be modeled as

$$
{\bf x}_{i}={\bm{\mu}}_{a}+{\bf C}_{a}^{\frac{1}{2}}{\bf z}_{i}
$$

where ${\bf z}_{i}\in\mathbb{R}^{p}$ is uniformly distributed at random on the $\sqrt{p}$-radius sphere $\mathcal{S}^{p-1}$ of $\mathbb{R}^{p}$, and ${\bm{\mu}}_{a}\in\mathbb{R}^{p}$, ${\bf C}_{a}\in\mathbb{R}^{p\times p}$ are the deterministic class means and class covariances of ${\bf x}_{i}$.

The Neural Collapse (NC) phenomenon [[4](#ref-4)] occurs when several conditions are met for features extracted using a DNN model $f$. These conditions are: $i)$ The within-class variability of features obtained before the last layer of $f$ converges to zero. $ii)$ The features extracted from samples of each class converge to their class means, forming an ETF. $iii)$ The normalized weight vector corresponding to each class features extracted at the last linear layer of $f$ converges to the corresponding class mean of the features. Now, let ${\bf X}=[{\bf x}_{i}]_{i=1}^{n}\in\mathbb{R}^{p\times n}$, ${\bf M}=[{\bm{\mu}}_{i}]_{i=1}^{K}\in\mathbb{R}^{p\times K}$, and ${\bf C}^{\circ}=\sum_{a=1}^{K}\frac{n_{a}}{n}{\bf C}_{a}$. We can associate the NC properties as follows:

1. Property $i)$ is equivalent to ${\bf C}^{\circ}\to{\bf 0}$.
2. Property $ii)$ is equivalent to ${\bf X}^{T}{\bf X}\to{\bf M}^{T}{\bf M}$.
3. Property $iii)$ states that the weight matrix of the classifier is ${\bf W}=\sqrt{\frac{K}{K-1}}{\bf PQ}$ where ${\bf P}={\bf I}_{K}-\frac{1}{K}{\bf 1}_{K}{\bf 1}_{K}^{T}$ and ${\bf Q}\in\mathbb{R}^{K\times p}$ is a random orthogonal matrix.

A linear classifier with the weights ${\bf W}$ is called a *fixed ETF classifier*.

Our objective is to establish the equivalence between the properties of NC and the use of linear random features. To this end, we define random features by $\sigma({\bf WX})$ with ${\bf W}$ and ${\bf X}$ defined earlier, and $\sigma(\cdot)$ a generic activation function. Our goal is to prove that a linear activation $\sigma(t)=t$ achieves NC.

We make use of existing RMT results in this context. While various RMT algorithms [[12](#ref-12), [13](#ref-13), [14](#ref-14)] have been developed to discriminate both class means and class covariances of features ${\bf x}_{i}$, it turns out that for the final stages of training, discriminating only the class means is sufficient to improve robustness and generalization of classifiers.

Since the properties of NC are summarized in terms of features covariance, we define the kernel (random feature covariance) by ${\bf K}=\frac{1}{p}\mathbb{E}_{{\bf W}}\sigma({\bf WX})^{T}\sigma({\bf WX}),$ where the expectation is over the set of orthogonal random matrices. Under specific growth rates (with respect to the dimension of features) assumptions on class mean and class covariance functionals, [[10](#ref-10)] provides a random equivalent of ${\bf K}$ as a function of class means and covariances, for a broad class of activation functions that satisfy boundedness of their first and second derivatives. Theorem $1$ in [[10](#ref-10)] states that the kernel corresponding to random features can be decomposed into two terms:

1. $d_{1}{\bf X}^{T}{\bf X}=d_{1}\cdot\left({\bf Z}+{\bf M}\frac{{\bf J}^{\sf T}}{\sqrt{p}}\right)^{\sf T}\left({\bf Z}+{\bf M}\frac{{\bf J}^{\sf T}}{\sqrt{p}}\right)$ which is essentially the kernel of the features when no random projection is applied. This means that the kernel term $d_{1}{\bf X}^{T}{\bf X}$ retains the inherent structure of the features ${\bf X}$.
2. $d_{2}\cdot\left({\bm{\phi}}+{\bf VAV}^{\sf T}\right)$ only containing information about the class covariances (${\rm tr}{\bf C}_{a}^{\circ},{\rm tr}{\bf C}_{a}^{\circ}{\bf C}_{b}^{\circ}$). This means that the kernel term responsible for class covariances vanishes.

According to Property $i)$ of NC, ${\bf C}_{a}^{\circ}\to 0$ (as ${\bf C}^{\circ}=\sum_{a=1}^{K}\frac{n_{a}}{n}{\bf C}_{a}\to{\bf 0}$). Consequently, we want $d_{2}=0$ to achieve Property $i).$ Regarding Property $2,$ as long as the features are extracted from a stronger feature extractor, $d_{1}{\bf X}^{T}{\bf X}$ will be closer to ${\bf M}^{T}{\bf M}$. In other words, a stronger feature extractor will have a lower energy for the matrix ${\bf Z}$ compared to the signal matrix ${\bf M}$. For a linear activation function $\sigma(t)=t,$ $d_{1}=1$ and $d_{2}=0$ implying that training a strong feature extractor along with a fixed linear random projector, results in maximal class separation. Note that ${\bf Z}$ contains random Gaussian columns with zero mean and covariance ${\bf C}_{a}$. The use of a linear random classifier to train the feature extractor forces ${\bf C}_{a}$ to be negligible.

*[Inline SVG figure not rendered]*

**Figure 2:** Test MSE. Random feature regression with activation function $\sigma(t)=a_{2}t^{2}+t$. Features extracted from the STL dataset using RN50 model pretrained on Imagenet.

![Figure](https://arxiv.org/html/2402.18614v1/images/merged.png)

**Figure 3:** Heatmap of the covariance matrices ${\bf C}^{\circ}$ of features obtained after transfer learning on the Flowers dataset using the RN101 model pretrained on the ImageNet dataset. $a)$ Trainable model with $\frac{1}{p}{\rm tr}{\bf C}^{\circ}=0.16$, $b)$ SW with $\frac{1}{p}{\rm tr}{\bf C}^{\circ}=0.04$ and $c)$ Fixed model with $\frac{1}{p}{\rm tr}{\bf C}^{\circ}=0.01$.

### 3.2 Practical implications for transfer learning

We first illustrate the observations in the previous section in a transfer regression setup. The goal is to show that, in that scenario, linear random features (i.e., $\sigma(t)=t$) transfer better than non-linear random features (i.e., $\sigma(t)\neq t$). We train the ResNet50 (RN50) model on the source domain dataset $S$ (ImageNet) [[15](#ref-15)]. We then extract features from images of the target domain $T$ (STL dataset) [[16](#ref-16)]. We then apply a regression model on $\sigma({\bf WX})$ with polynomial activation function $\sigma(t)=a_{2}t^{2}+t$ to the target features. Figure 2 shows the test Mean Squared Error (MSE) as a function of $a_{2}$[^1]. We can see from Figure 2 that the linear activation is optimal when using the *expressive* feature extractor RN50.

[^1]: Note that for a polynomial activation function $\sigma(t)=a_{2}t^{2}+a_{1}t,$ $d_{1}=a_{1}^{2}$ and $d_{2}=2a_{2}^{2}$.

Next, we consider transfer learning experiments on DNN models. Our transfer learning framework follows the illustration in Figure 1. A DNN model was pretrained on a source dataset $S$ using two strategies: $i)$ classical pretraining where a linear classifier is trained along the DNN’s backbone; $ii)$ only the backbone is trained with the classifier fixed as a linear random layer following ETF geometry. We then finetune the pretrained model on a target dataset $T.$ We conducted a series of experiments to evaluate the transferability of DNNs trained with fixed ETF classifiers. Our main objective is to demonstrate the superior performance of these models when transferring to new domains, especially when dealing with out-of-distribution datasets.

We employed two DNN architectures: ResNet50 and ResNet101, and pretrained them on the popular ImageNet dataset. Subsequently, we performed transfer experiments on the following target datasets: CIFAR100 [[17](#ref-17)], CIFAR10 [[17](#ref-17)], STL10 [[16](#ref-16)], Oxford Pets [[18](#ref-18)], Oxford Flowers [[19](#ref-19)], DTD [[20](#ref-20)], SVHN [[21](#ref-21)].

We pretrained both ResNet50 and ResNet101 [[22](#ref-22)] backbones using three different strategies:

1. *Trainable Model*: Training with a trainable linear classifier.
2. *SW*: Training with the Switchable Whitening [[6](#ref-6)] method that explicitly whiten class covariances during pretraining.
3. *Fixed Model (Ours)*: Training with a fixed ETF classifier, enforcing class separation through implicit minimization of class covariances.

RN50 models were trained for $180$ epochs and RN101 were pretrained for $100$ epochs with an initial learning rate of 0.01, a batch size of 128, momentum of 0.9, and weight decay of $2\times 10^{-4}$. We applied standard data augmentation and normalization for each corresponding dataset.

For the transfer learning experiments, we fine-tuned each model on the target datasets, starting from the checkpoint of the aforementioned methods. Table 1 summarizes the results of these experiments.

**Table 1:** Analyses for transfer learning using RN50/RN101 models pretrained on the ImageNet (Source **S**) and finetuned on the transfer datasets (Target **T**).

|  | **Transfer data** | **Model** | **RN50** | **RN101** |  |
| --- | --- | --- | --- | --- | --- |
| **In Domain** | ImageNet (**S**) | Trainable Model | $75.25$ | ${\bf 79.20}$ |  |
| **In Domain** | ImageNet (**S**) | SW | ${\bf 77.93}$ | $79.13$ |  |
| **In Domain** |  | Fixed Model (ours) | $76.72$ | $77.29$ |  |
| **In Domain** | CIFAR100 (**T**) | Trainable Model | $61.59$ | $59.86$ |  |
| **In Domain** | CIFAR100 (**T**) | SW | ${\bf 62.55}$ | $60.30$ |  |
| **In Domain** | CIFAR100 (**T**) | Fixed Model (ours) | $62.33$ | ${\bf 62.38}$ |  |
| **In Domain** | CIFAR10 (**T**) | Trainable Model | ${\bf 89.56}$ | $87.93$ |  |
| **In Domain** | CIFAR10 (**T**) | SW | $88.68$ | ${\bf 88.43}$ |  |
| **In Domain** | CIFAR10 (**T**) | Fixed Model (ours) | $89.33$ | $88.38$ |  |
| **In Domain** | STL10 (**T**) | Trainable Model | $60.03$ | $56.32$ |  |
| **In Domain** | STL10 (**T**) | SW | $63.32$ | $61.91$ |  |
|  | STL10 (**T**) | Fixed Model (ours) | ${\bf 63.73}$ | ${\bf 65.17}$ |  |
| **Out of Domain** | SVHN (**T**) | Trainable model | $95.10$ | $95.56$ |  |
| **Out of Domain** | SVHN (**T**) | SW | ${\bf 95.67}$ | ${\bf 95.67}$ |  |
| **Out of Domain** | SVHN (**T**) | Fixed Model (ours) | $94.40$ | $95.02$ |  |
| **Out of Domain** | Pets (**T**) | Trainable Model | $40.50$ | $46.47$ |  |
| **Out of Domain** | Pets (**T**) | SW | $39.22$ | $45.10$ |  |
| **Out of Domain** | Pets (**T**) | Fixed Model (ours) | ${\bf 48.32}$ | ${\bf 53.17}$ |  |
| **Out of Domain** | Flowers (**T**) | Trainable model | $38.05$ | $37.09$ |  |
| **Out of Domain** | Flowers (**T**) | SW | $41.56$ | $44.07$ |  |
| **Out of Domain** | Flowers (**T**) | Fixed Model (ours) | ${\bf 60.30}$ | ${\bf 57.03}$ |  |
| **Out of Domain** | DTD (**T**) | Trainable model | $29.09$ | $28.24$ |  |
| **Out of Domain** | DTD (**T**) | SW | $24.62$ | $30.74$ |  |
| **Out of Domain** | DTD (**T**) | Fixed Model (ours) | ${\bf 40.90}$ | ${\bf 34.68}$ |  |

The results presented in Table 1 highlight the effectiveness of utilizing DNN models trained with fixed ETF classifiers for transfer learning tasks. We have split the results into “In-domain" and “Out-Of-Domain" categories to showcase the difference in accuracy of models between both domain-specific and domain-agnostic transfer learning tasks.

**In-Domain Transfer**: The three models achieve comparable accuracy. When the source dataset $S$ and target dataset $T$ have lower domain shift, minimizing the class covariances during adaptation will have a small effect as the class-covariances of the similar source domain data have already been made negligeable during pretraining.

**Out-Of-Domain Transfer**: Here, our approach consistently outperforms the baseline methods across all datasets and architectures, with a gain of up to $19\%$ compared to the SW [[6](#ref-6)] method. This suggests that the model excels at adapting to different and unrelated data distributions. When the source domain $S$ has already undergone the implicit minimization of class covariances, the fine-tuned model benefits from this property. In out-of-distribution domains, class covariances can significantly vary from the source domain. By implicitly minimizing these covariances during training, the model becomes more robust to domain shifts. It will tend to focus more on relevant features for class separation rather than domain-specific covariances. This is highlighted in Figure 3 where the covariance ${\bf C}^{\circ}{}$ of the extracted features from the finetuned model is closer to ${\bf 0}$ for the fixed ETF model than it is for the baseline models (*Trainable* and *SW*).

## 4 Conclusion

In this paper, we have investigated the concept of utilizing DNN models trained with fixed random classifiers for enhanced transferability in downstream tasks. We have shown that a random projector with a linear activation function, applied to features extracted from DNN models, offers strong transfer performances especially in scenarios involving out-of-distribution domains, on a range of fine-grained image classification tasks. By implicitly minimizing class covariances during pretraining, the models tend to focus on essential features for class separation, reducing dependency on domain-specific variations. This work provides a practical strategy for improving transfer learning on challenging out-of-distribution target domains, opening up avenues for future research in advancing the state-of-the-art on transfer learning with “foundation models".

## References

- [1] Jianfeng Lu and Stefan Steinerberger, “Neural collapse with cross-entropy loss,” arXiv:2012.08465, 2020.
- [2] Yibo Yang, Shixiang Chen, Xiangtai Li, Liang Xie, Lin Zhouchen, and Dacheng Tao, “Inducing neural collapse in imbalanced learning: Do we really need a learnable classifier at the end of deep neural network,” NeurIPS, vol. 35, pp. 37991–38002, 2022.
- [3] Yibo Yang, Haobo Yuan, Xiangtai Li, Zhouchen Lin, Philip Torr, and Dacheng Tao, “Neural collapse inspired feature-classifier alignment for few-shot class incremental learning,” arXiv:2302.03004, 2023.
- [4] Vardan Papyan, XY Han, and David L Donoho, “Prevalence of neural collapse during the terminal phase of deep learning training,” PNAS, vol. 117, no. 40, pp. 24652–24663, 2020.
- [5] Peifeng Gao, Qianqian Xu, Peisong Wen, Huiyang Shao, Zhiyong Yang, and Qingming Huang, “A study of neural collapse phenomenon: Grassmannian frame, symmetry, generalization,” arXiv:2304.08914, 2023.
- [6] Xingang Pan, Xiaohang Zhan, Jianping Shi, Xiaoou Tang, and Ping Luo, “Switchable whitening for deep representation learning,” in Proceedings of the IEEE/CVF International Conference on Computer Vision, 2019, pp. 1863–1871.
- [7] XY Han, Vardan Papyan, and David L Donoho, “Neural collapse under mse loss: Proximity to and dynamics on the central path,” arXiv:2106.02073, 2021.
- [8] Zhihui Zhu, Tianyu Ding, Jinxin Zhou, Xiao Li, Chong You, Jeremias Sulam, and Qing Qu, “A geometric analysis of neural collapse with unconstrained features,” Advances in Neural Information Processing Systems, vol. 34, pp. 29820–29834, 2021.
- [9] Ali Rahimi and Benjamin Recht, “Random features for large-scale kernel machines,” Advances in neural information processing systems, vol. 20, 2007.
- [10] Hafiz Tiomoko Ali, Zhenyu Liao, and Romain Couillet, “Random matrices in service of ml footprint: ternary random features with no performance loss,” arXiv:2110.01899, 2021.
- [11] Mohamed El Amine Seddik, Cosme Louart, Mohamed Tamaazousti, and Romain Couillet, “Random matrix theory proves that deep learning representations of gan-data behave as gaussian mixtures,” in ICML. PMLR, 2020, pp. 8573–8582.
- [12] Hafiz Tiomoko Ali, Abla Kammoun, and Romain Couillet, “Random matrix-improved kernels for large dimensional spectral clustering,” in SSP, 2018, pp. 453–457.
- [13] Zhenyu Liao and Romain Couillet, “On inner-product kernels of high dimensional data,” in CAMSAP. IEEE, 2019, pp. 579–583.
- [14] Romain Couillet and Florent Benaych-Georges, “Kernel spectral clustering of large dimensional data,” Electronic Journal of Statistics, vol. 10, pp. 1393–1454, 2016.
- [15] J. Deng, W. Dong, R. Socher, L.-J. Li, K. Li, and L. Fei-Fei, “ImageNet: A Large-Scale Hierarchical Image Database,” in CVPR, 2009.
- [16] Adam Coates, Andrew Ng, and Honglak Lee, “An analysis of single-layer networks in unsupervised feature learning,” in AISTATS, 2011, pp. 215–223.
- [17] Alex Krizhevsky, Geoffrey Hinton, et al., “Learning multiple layers of features from tiny images,” 2009.
- [18] Omkar M Parkhi, Andrea Vedaldi, Andrew Zisserman, and CV Jawahar, “Cats and dogs,” in CVPR. IEEE, 2012, pp. 3498–3505.
- [19] M-E Nilsback and Andrew Zisserman, “A visual vocabulary for flower classification,” in CVPR. IEEE, 2006, vol. 2, pp. 1447–1454.
- [20] M. Cimpoi, S. Maji, I. Kokkinos, S. Mohamed, , and A. Vedaldi, “Describing textures in the wild,” in Proceedings of the IEEE Conf. on Computer Vision and Pattern Recognition (CVPR), 2014.
- [21] Yuval Netzer, Tao Wang, Adam Coates, Alessandro Bissacco, Bo Wu, and Andrew Y Ng, “Reading digits in natural images with unsupervised feature learning,” 2011.
- [22] Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun, “Deep residual learning for image recognition,” in CVPR, 2016, pp. 770–778.