"""Build expo/data.js from a local formalpedia snapshot.

Usage: python3 build_data.py <dir with meta.json and defs/*.lean>

meta.json maps a theorem_name to its formalpedia index record; defs/<name>.lean
holds the matching statement file. Both come from
https://github.com/prove2me/formalpedia (envs/c5ea003).
"""
import json
import re
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(__file__).with_name("data.js")
meta = json.loads((SRC / "meta.json").read_text())

COLLECTIONS = [
    {
        # Shuze Chen's candidate list on prove2.me (Formalpedia, Review view): missions grouped by tag,
        # definitions ranked by PageRank within each group. These are its first 10, in its order.
        "id": "prove2me-review",
        "kind": "review",
        "title": "Prove2me's review list",
        "area": "Prove2me review list",
        "featured": True,
        "statement": r"""Ten definitions Prove2me wants reviewed. Prove2me grouped its missions by tag and ranked the definitions in each group by PageRank on the dependency graph, so these are definitions that much else builds on. Each comes with other papers' formalizations of the same concept, or, where there are none, explanations written for it and checked against its Lean.""",
        "defs": ["WassersteinDRO_Duality_empiricalDistribution", "AubinLipschitz_effDom", "EthierKurtz_itoStepSum",
                 "EthierKurtz_itoStepValue", "RandomGradFree_Nonsmooth_IsMetricProjection", "HighDimProb_SparseRecovery_L2Norm",
                 "MahlerConjecture", "Supermodularity_Cooperative_ShapleyValue", "WildeQIT_binaryEntropy",
                 "EthierKurtz_HasBrownianItoIntegral"],
    },
    {
        "id": "riemann-hypothesis",
        "theorem": "Riemann_hypothesis",
        "title": "The Riemann hypothesis: every nontrivial zero of ζ has real part 1/2",
        "paper": "Riemann, Über die Anzahl der Primzahlen unter einer gegebenen Grösse (1859)",
        "area": "Number theory",
        "featured": True,
        # The standard statement; it matches the Lean theorem (zeros with 0 < Re s < 1 have Re s = 1/2).
        "statement": r"""The **Riemann zeta function** is defined for $\operatorname{Re}(s) > 1$ by
$$\zeta(s) = \sum_{n=1}^{\infty} \frac{1}{n^{s}},$$
and extends by analytic continuation to a meromorphic function on $\mathbb{C}$ whose only pole is a simple pole at $s = 1$. It vanishes at the negative even integers $-2, -4, -6, \dots$ (the *trivial zeros*). All its other zeros, the *nontrivial zeros*, lie in the *critical strip* $0 < \operatorname{Re}(s) < 1$.

**Riemann hypothesis.** Every nontrivial zero of $\zeta$ lies on the *critical line* $\operatorname{Re}(s) = \tfrac12$: if $\zeta(s) = 0$ and $0 < \operatorname{Re}(s) < 1$, then $\operatorname{Re}(s) = \tfrac12$.""",
        # Every definition file on one accepted proof path (Formalpedia dependency graph),
        # minus six that only hold Lean plumbing (instances, helper commands, imports).
        "defs": ["MasulloRH_RegularizedTrace", "MasulloRH_RationalTrace", "ConnesRZ_weil_defs",
                 "Zeta23_Tail", "Zeta23_Assembly_Inputs", "Zeta23_Defs",
                 "Zeta23_LinAlg_HermitianPosPart", "Zeta23_LinAlg_PosIndex", "Zeta23_LinAlg_Sylvester",
                 "Zeta23_LinAlg_VonNeumann", "Zeta23_Tail_Basic", "Zeta23_Tail_RankOne",
                 "Zeta23_FromPNTPlus_EulerMaclaurin", "Zeta23_FromPNTPlus_Sobolev", "Zeta23_FromPNTPlus_Rectangle",
                 "Zeta23_FromPNTPlus_ResidueCalcOnRectangles", "Zeta23_FromPNTPlus_StrongPNTPrefix", "Zeta23_FromPNTPlus_ZetaBounds",
                 "Zeta23_Hypotheses", "Zeta23_RvM_LocalCount", "Zeta23_Statement",
                 "Zeta23_Statement_SeamClosed", "Zeta23_ExplicitFormula", "Zeta23_GammaFacts_Series",
                 "Zeta23_GammaFacts_StirlingVert", "Zeta23_WeilEF_FullLine", "Zeta23_WeilEF_VerticalLine",
                 "Zeta23_WeilEF_ZeroSummability"],
    },
    {
        "id": "ucb-good-event",
        "theorem": "BanditAlgorithm.ucb_suboptimal_arm_good_event",
        "paper": "Lattimore & Szepesvári, Bandit Algorithms (Cambridge University Press, 2020)",
        "area": "Bandit algorithms",
        "defs": ["StochasticBandit", "BanditPolicy", "banditRegret", "ucbPolicy", "ucbStoppedCenteredSum"],
    },
    {
        "id": "fenchel-moreau",
        "theorem": "ConvexOptimization.fenchel_biconjugate_eq_self",
        "title": "The Fenchel–Moreau theorem: a convex function equals its own biconjugate",
        "paper": "Boyd & Vandenberghe, Convex Optimization (Cambridge University Press, 2004), §3.3.2",
        "area": "Convex optimization",
        "statement": r"""**Fenchel–Moreau theorem.** Let $f : \mathbb{R}^n \to \mathbb{R}$ be convex. Its conjugate is $f^{*}(y) = \sup_x \big(\langle x,y\rangle - f(x)\big)$, and its biconjugate is $f^{**} = (f^{*})^{*}$. Then $f^{**} = f$.""",
        "defs": ["fenchelConjugate", "fenchelBiconjugate"],
    },
    {
        "id": "double-dual-cone",
        "theorem": "ConvexOptimization.dualCone_dualCone_eq_closure_conicHull",
        "title": "The double dual cone of a set is its closed conic hull",
        "paper": "Boyd & Vandenberghe, Convex Optimization (Cambridge University Press, 2004), §2.6.1",
        "area": "Convex optimization",
        "statement": r"""**Double dual cone theorem.** For any set $K \subseteq \mathbb{R}^n$, let $K^{*} = \{y : \langle x,y\rangle \ge 0 \text{ for all } x \in K\}$ be its dual cone and $\operatorname{cone}(K)$ the set of finite nonnegative combinations of points of $K$. Then $K^{**} = \overline{\operatorname{cone}(K)}$: dualizing twice gives the closure of the conic hull.""",
        "defs": ["dualCone", "conicHull"],
    },
    {
        "id": "kkt-slater",
        "theorem": "ConvexOptimization.kkt_iff_optimal_slater",
        "paper": "Boyd & Vandenberghe, Convex Optimization (Cambridge University Press, 2004), §5.5.3",
        "area": "Convex optimization",
        "statement": r"""**KKT conditions under Slater's condition.** Consider minimizing $f_0(x)$ subject to $f_i(x) \le 0$ ($i = 1,\dots,m$) and $\langle a_j, x\rangle = b_j$ ($j = 1,\dots,p$), where $f_0,\dots,f_m$ are convex and differentiable and the $a_j$ are linearly independent. Suppose Slater's condition holds: some $\tilde x$ has $f_i(\tilde x) < 0$ for all $i$ and $\langle a_j,\tilde x\rangle = b_j$ for all $j$. Then $x^{\star}$ is optimal if and only if there are $\lambda \ge 0$ and $\nu$ with
$$\nabla f_0(x^{\star}) + \textstyle\sum_i \lambda_i \nabla f_i(x^{\star}) + \sum_j \nu_j a_j = 0, \qquad \lambda_i f_i(x^{\star}) = 0 \text{ for all } i,$$
and $x^{\star}$ is feasible.""",
        "defs": ["ConvexOptimization_lagrangeDuality", "ConvexOptimization_IsKKTPoint"],
    },
    {
        "id": "lp-integer-vertices",
        "theorem": "LinearOptimization.lp_bfs_integer_bound",
        "paper": "Bertsimas & Tsitsiklis, Introduction to Linear Optimization (Athena Scientific, 1997), Lemma 8.2",
        "area": "Linear optimization",
        "defs": ["Polyhedron", "ActiveConstraints", "BasicSolution", "Vertex"],
    },
]

# Other papers' formalizations of the same object, found in Formalpedia.
ALTS = {
    # Riemann hypothesis proof definitions
    "Zeta23_FromPNTPlus_EulerMaclaurin": ["EulerMaclaurin_defs", "NumberTheory_DedekindSum", "Zeta5_SourcePoleFun"],
    "Zeta23_FromPNTPlus_Sobolev": ["PrimeNumberTheoremAnd_Sobolev", "DeGiorgi_SobolevSpace", "GroundTheory_AutomorphicForms_PartialDifferential_Sobolev"],
    "Zeta23_FromPNTPlus_Rectangle": ["ResidueCalcOnRectangles_defs"],
    "Zeta23_FromPNTPlus_ResidueCalcOnRectangles": ["ResidueCalcOnRectangles_defs", "GroundTheory_GlobalFields_ComplexMultiplication_RectangleIntegral", "ArdaRH65K_RS_Strip", "Operator_Crouzeix_ContourIntegral"],
    "Zeta23_FromPNTPlus_StrongPNTPrefix": ["InfoShareH2_Hardy"],
    "Zeta23_FromPNTPlus_ZetaBounds": ["ZetaBounds_defs", "dusart_psi_433_20261014_ZetaEMDefs"],
    "Zeta23_RvM_LocalCount": ["Hadamard_ZeroCounting", "P2M_Def_Development_AbelianVarietyTheory_PublishedTheorems_AutomorphicForms__ZeroCount_7adbd364936f9fe0"],
    "Zeta23_Statement": ["Kawahira_zeta"],
    "Zeta23_Tail_RankOne": ["FlexRigidity_traceNorm", "QEC_Semantics_Channels_TraceNorm", "QEC_Semantics_Core_OperatorTraceNorm"],
    "Zeta23_LinAlg_HermitianPosPart": ["SQMeanEstimation_posPart"],
    "Zeta23_LinAlg_Sylvester": ["Formalism_HermitianCurvature_HermitianCurvatureProofs_HermitianFormBasics", "Development_AutomorphicArithmetic_IntegralCasts_CapelliIdentities_HermitianForm"],
    "Zeta23_GammaFacts_Series": ["dusart_psi_433_20261014_GammaDigammaSeries"],
    "Zeta23_GammaFacts_StirlingVert": ["dusart_psi_433_20261014_GammaStirling"],
    "Zeta23_ExplicitFormula": ["Formalism_PeriodIntegrals_ExplicitFormula"],
    "ConnesRZ_weil_defs": ["ConnesGreen_small_support_constants"],
    "Zeta23_WeilEF_ZeroSummability": ["Development_AbelianVarietyTheory_Proofs_GlobalInterpolation_LogDerivRiemannZetaLocalZeroSum", "dusart_psi_433_20261014_PsiZeroSum"],
    "StochasticBandit": ["IntroBandits_Model", "RegretBandits_Stochastic_model", "ExploreFirst_Asymptotic_Setting"],
    "banditRegret": ["FoundationsRL_Bandits_regret", "SparseBatchBandit_regret", "ShrinkingUCB_regret"],
    "ucbPolicy": ["ImprovedLinBandits_UCBDelta_IsUCBDeltaRun", "LightTailBandit_IsUCBRun"],
    "fenchelConjugate": ["DualTwoStageRO_conj", "DiscreteConvex_CombinatorialB_Conjugate", "DiscreteConvex_IntegralConvexityB_ConjF",
                         "RockafellarMaxMono_Shared_Conj", "SConvexGS_convexConj", "PWDB_conj"],
    "fenchelBiconjugate": ["IsodiamVar_Simplex_Supplement_Legendre"],
    "dualCone": ["ConeLifts_Shared_dualCone", "RegimeDRCVaR_dualCone"],
    "ConvexOptimization_lagrangeDuality": ["FirstOrderOpt_ConvexTheory_lagrangian", "KallMayerSLP_KKT_lagrangian"],
    "ConvexOptimization_IsKKTPoint": ["KallMayerSLP_KKT_IsKKT", "TRSHolderKL_IsKKT", "GhostPenalty_IsKKT"],
    "Polyhedron": ["CombOpt_MatchingPolytope_IsPolyhedron", "CombOpt_ChvatalRank_IsPolyhedron", "RobustToDynamics_polyhedron",
                   "PConeEB_IsPolyhedralSet", "CombOpt_MatroidIntersectionPolytope_polyhedron"],
    "ActiveConstraints": ["KallMayerSLP_KKT_activeSet", "CalamaiMore_ActiveSet_polyhedron"],
    "BasicSolution": ["EnvelopeMSLP_basicSolution"],
    "Vertex": ["CombOpt_MatchingPolytope_IsVertex"],
    # Prove2me review list
    "WassersteinDRO_Duality_empiricalDistribution": ["PlugInRisk_empiricalMeasure", "SubsampVB_Consist_Empirical", "PersuadeFly_empiricalDist",
        "WassersteinDRO_Guarantees_empiricalDistribution", "WassersteinDRO_Regularization_empiricalDistribution",
        "WassersteinDRO_ConvexLossP1_empirical", "RegimeDRCVaR_empiricalMeasure", "SampleComplexityRL_Exploration_Empirical"],
    "AubinLipschitz_effDom": ["TiltedCvx_effDom", "DiscreteConvex_IntegralConvexityB_DomE", "DiscreteConvex_AlgorithmsC_DomR",
        "DualityStability_StrongDuality_Supplement_EffectiveDomains"],
    "EthierKurtz_itoStepSum": ["GPhNGIDiffusion_OccupationCLT_Ito", "PeskirShiryaev_LocalTime_LTBasic"],
    "EthierKurtz_itoStepValue": ["KLSModular_LevyStochCalc_Brownian_ItoAlgebraAssociativity", "BrownianMotion_StochasticIntegral_SimpleProcess_F000",
        "KLSModular_LevyStochCalc_Brownian_ItoFormulaGrid", "KLSModular_LevyStochCalc_Brownian_ItoIncrementMomentRestrict"],
    "RandomGradFree_Nonsmooth_IsMetricProjection": ["PerspEpi_projC", "ConstrSOSP_IsProj", "OrabonaOL_OGD_IsEuclideanProj",
        "SolodovSvaiterVI_Alg21_projOnto", "PolicyGradTheory_ProjGA_Projection", "HOTrap_boxProj"],
    "HighDimProb_SparseRecovery_L2Norm": ["GeomRescale_norm2", "KTUnitary_Synth_vecNorm", "DynTargetMV_sqNorm"],
    "MahlerConjecture": ["UniversalBarrier_NSC_Model", "LovaszSchrijver_Defect_Basic"],
    "Supermodularity_Cooperative_ShapleyValue": ["MondererShapley_Participation_shapleyOn", "CompDesign_Supplement_shapleyPay"],
    "WildeQIT_binaryEntropy": ["SelectiveDPT_H2", "HoneycombCodes_H2", "SquashedKey_KeyBoundFunction", "KSATSingleFlip_Connect_WitnessRate"],
    "EthierKurtz_HasBrownianItoIntegral": ["KLSModular_LevyStochCalc_Brownian_ItoL2CompletionApi",
        "BrownianMotion_StochasticIntegral_StochasticIntegral_F000", "DRSB_SILin"],
}


# Sonnet's verdict on each alternate vs. the first formalization in its group
# (same / special_case / variant / different); only the first two are kept.
JUDGE_LABELS = json.loads(Path(__file__).with_name("judge.json").read_text())
KEEP = {"same", "special_case"}


# Formalizations whose statement is project boilerplate rather than an explanation of the object.
NO_EXPLANATION = {"dusart_psi_433_20261014_ZetaEMDefs"}


# Explanations written for a proof's own definitions (no other paper formalizes them): several
# plain-language versions of the same Lean, each conditioned on how the proof uses it, kept only
# if an independent check against the Lean passed. {def: [{"angle", "text", "check"}]}
GENERATED = json.loads(Path(__file__).with_name("generated.json").read_text()) \
    if Path(__file__).with_name("generated.json").exists() else {}
ANGLES = {"formal": "Formal first", "intuition": "Intuition first", "role": "Role in the proof", "example": "Example first"}


def generated_versions(name):
    base = version_of(name)
    return [dict(base, id=f"{name}--gen-{g['angle']}", author="Claude Sonnet", origin=g.get("origin", "Written for this proof"),
                 angle=ANGLES.get(g["angle"], g["angle"]), text=g["text"])
            for g in GENERATED.get(name, []) if g.get("check", "ok") == "ok"]


def matches(group, name):
    return name not in NO_EXPLANATION and JUDGE_LABELS.get(group, {}).get(name, {}).get("label") in KEEP


def drop_note(text):
    """Remove the formalizer's closing **Formalization Note** paragraph."""
    return re.split(r"\n\n(?:\*\*)?Formalization Note\.?(?:\*\*)?:?", text)[0].strip()


def version_of(name):
    """One formalization's own explanation, with its Lean and where it comes from."""
    r = meta[name]
    dtext = (SRC / "defs" / f"{name}.lean").read_text()
    return {
        "id": f"{name}--p2m", "author": r["author"], "origin": "Prove2me statement",
        "text": drop_note(header_field(dtext, "statement")), "leanName": name, "lean": lean_body(dtext),
        "url": r.get("url") or f"https://prove2.me/theorems/{r['id']}", "source": r["source"],
        "context": r["title"] or name,
    }


# Short titles for definitions whose formalpedia record has none.
TITLES = {
    "StochasticBandit": "Stochastic bandit, optimal mean and gaps",
    "BanditPolicy": "Bandit policy and the canonical bandit model",
    "banditRegret": "Expected regret",
    "ucbPolicy": "The UCB(δ) policy",
    "GittinsIndex": "Markov bandits and the Gittins index",
    "matrix_completion_basic": "Nuclear-norm matrix completion",
    "matrix_completion_svd": "SVD data and coherence assumptions",
    "matrix_completion_schatten": "Schatten norms",
    "matrix_completion_bernoulli": "Bernoulli sampling model",
    "matrix_completion_tangent": "Tangent-space sampling operators",
    "MahlerConjecture": "Coordinate polar set (for Mahler's conjecture)",
}


def header_field(text, field):
    """Return a `-- field:` block from a formalpedia file header."""
    out, on = [], False
    for line in text.splitlines():
        if not line.startswith("--"):
            break
        m = re.match(r"^-- (\w+):\s*$", line)
        if m:
            on = m.group(1) == field
            continue
        if re.match(r"^-- \w+\s*:", line):
            on = False
            continue
        if on:
            out.append(line[5:] if line.startswith("--   ") else line[2:].lstrip())
    return "\n".join(out).strip()


def lean_body(text):
    """The Lean source without the platform header and imports."""
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (lines[i].startswith("--") or lines[i].startswith("import") or not lines[i].strip()):
        i += 1
    return "\n".join(lines[i:]).strip()


defs = {}
collections = []
for c in COLLECTIONS:
    # A proof collection has a theorem; a list collection (e.g. Prove2me's review list) does not.
    rec = meta[c["theorem"]] if c.get("theorem") else {}
    text = (SRC / "defs" / f"{c['theorem']}.lean").read_text() if c.get("theorem") else ""
    entry = {
        "id": c["id"],
        "area": c["area"],
        "featured": c.get("featured", False),
        "theorem": c.get("theorem"),
        "title": c.get("title") or rec["title"],
        "paper": c.get("paper"),
        "statement": c.get("statement") or drop_note(header_field(text, "statement")),
        "author": rec.get("author"),
        "url": rec.get("url"),
        "defs": c["defs"],
    }
    if c.get("kind"):
        entry["kind"] = c["kind"]
    collections.append(entry)
    for name in c["defs"]:
        if name in defs:
            continue
        r = meta[name]
        versions = [version_of(name)] + [version_of(a) for a in ALTS.get(name, []) if matches(name, a)]
        if len(versions) == 1:
            versions += generated_versions(name)
        defs[name] = {
            "name": name,
            "title": r["title"] or TITLES.get(name, name),
            "author": r["author"],
            "url": r["url"],
            "source": r["source"],
            "lean": None,  # each version carries its own Lean
            "versions": versions,
        }

# One object defined separately in several papers: each formalization's own
# explanation is a version, and each version carries its own Lean.
OBJECTS = [
    {
        "id": "total-variation",
        "area": "Probability",
        "name": "TotalVariationDistance",
        "title": "Total variation distance",
        "statement": r"""The **total variation distance** between two probability distributions is the largest difference in the probability they give to the same event. Formalpedia defines it separately in many papers, each in its own setting: finite sets, general measures, the torus, outputs of samplers. Each version below explains its own paper's definition, so judge whether it is clear and matches *its own* Lean.""",
        "versions": ["TotalVariationDist", "FoundationsRL_DECLower_tvDist", "PlantedSubgraphLD_tvDist",
                     "HybridXorLift_tvDist", "SamplingAC0_tvDist", "GevreyGibbsSep_tv", "QiOPoQ_samplerTV"],
    },
    {
        "id": "markov-chain", "area": "Probability", "name": "MarkovChain", "title": "Markov chain",
        "statement": r"""A **Markov chain** is a random sequence $X_0, X_1, \dots$ whose next state depends only on the current one: given $X_n = i$, the next state is drawn from a fixed transition law $P(i, \cdot)$, whatever happened before. Papers set it up differently: as a property of a process, as the law of the whole path built from an initial distribution and a transition kernel, on countable or general state spaces.""",
        "versions": ["ProcessingNetworks_MArP_IsDTMC", "TierneyMH_Peskun_chainMeasure", "MarkovSA_IsMarkovWrt",
                     "QuantileMDP_Supplement_IsFiniteMarkovChain", "PoissonDirichlet_Chain_Markov", "TentNoise_pathLaw"],
    },
    {
        "id": "shannon-entropy", "area": "Information theory", "name": "ShannonEntropy", "title": "Shannon entropy",
        "statement": r"""**Shannon entropy** measures the average uncertainty of a random outcome, $H(p) = -\sum_x p(x) \log p(x)$. Papers differ in the base of the logarithm (bits or nats) and in what they take as input: a distribution, a vector of masses, or a random variable.""",
        "versions": ["BBPSSW_Distill_shannonBits", "FuchsVdGraaf_entropy", "EliasGlobalClock_LowerBound_finiteEntropy",
                     "WildeQIT_entropy", "FuchsThesis_Types_entropy"],
    },
    {
        "id": "kl-divergence", "area": "Information theory", "name": "KLDivergence", "title": "Kullback–Leibler divergence",
        "statement": r"""The **Kullback–Leibler divergence** (relative entropy) $D(P \| Q) = \sum_x P(x) \log \frac{P(x)}{Q(x)}$ measures how far a distribution $P$ is from a reference $Q$. Versions differ in setting (finite sets or densities), in the base of the logarithm, and in how they treat $Q(x) = 0$.""",
        "versions": ["RobustKellyTV_kl", "FlexRigidity_klDiv", "BousquetElisseeff_KLReg_relEnt"],
    },
    {
        "id": "mutual-information", "area": "Information theory", "name": "MutualInformation", "title": "Mutual information",
        "statement": r"""**Mutual information** $I(X; Y)$ measures how much knowing one random variable tells you about another. Versions define it through entropies, $H(X) - H(X \mid Y)$, or as the KL divergence between the joint law and the product of the marginals.""",
        "versions": ["WildeQIT_mutualInfo", "ThompsonTutorial_InfoRatio_mutualInfo", "BayesianHistoryMutualInformation"],
    },
    {
        "id": "nash-equilibrium", "area": "Game theory", "name": "NashEquilibrium", "title": "Nash equilibrium",
        "statement": r"""A **Nash equilibrium** is a choice of strategies in which no player can do better by changing only their own strategy. Each paper states it for its own game, so the versions differ in how players, strategies and payoffs are set up.""",
        "versions": ["PureNashHard_IsPNE", "ImbalPricing_IsPureNash", "NashStackelberg_IsPNE", "QuasiStrictNE_IsNE",
                     "CompDesignBFM_IsPNE", "HRRPIncentives_SchemeI_IsEquilibrium"],
    },
    {
        "id": "regret", "area": "Online learning", "name": "Regret", "title": "Regret",
        "statement": r"""**Regret** compares the total loss of an online learner with the loss of the best fixed choice in hindsight. Versions differ in what the comparator is, whether losses or rewards are used, and whether an expectation is taken.""",
        "versions": ["StochLinOpt_ConfBall2_regret", "MohriFoML_OnlineToBatch_regret", "UCalibDirichlet_regret",
                     "IAFTRL_regretVs", "FirstOrderFG_Reg"],
    },
    {
        "id": "rademacher-complexity", "area": "Learning theory", "name": "RademacherComplexity", "title": "Rademacher complexity",
        "statement": r"""The **Rademacher complexity** of a class of functions measures how well the class can match random signs $\pm 1$ on a random sample. It is a standard measure of how much a class can overfit.""",
        "versions": ["BartlettBousquetMendelson_LocalRad_rademacherAvg", "EffRobustLearn_rademacherD"],
    },
]
JUDGE = " Each version explains its own paper's definition, so judge whether it is clear and matches *its own* Lean."
for o in OBJECTS[1:]:
    o["statement"] += JUDGE
for o in OBJECTS:
    versions = [version_of(n) for i, n in enumerate(o["versions"]) if i == 0 or matches(o["name"], n)]
    if len(versions) < 2:
        continue
    defs[o["name"]] = {"name": o["name"], "title": o["title"], "author": f"{len(versions)} formalizations",
                       "url": None, "source": "", "lean": None, "versions": versions}
    collections.append({
        "id": o["id"], "kind": "object", "area": o["area"], "featured": False, "theorem": None,
        "title": o["title"], "statement": o["statement"], "author": None, "url": None, "defs": [o["name"]],
    })

playable = {n for n, x in defs.items() if len(x["versions"]) > 1}
collections = [c for c in collections if c.get("featured") or set(c["defs"]) & playable]
# Within a proof, list the definitions that have other formalizations (something to rate) first.
for c in collections:
    c["defs"] = sorted(c["defs"], key=lambda n: n not in playable)
# Sonnet's check of whether each explanation can be understood without its paper:
# {version id: {"ok": bool, "why": str}}. Copied onto each version as selfContained (and why not).
SELF_CONTAINED = json.loads(Path(__file__).with_name("selfcontained.json").read_text()) \
    if Path(__file__).with_name("selfcontained.json").exists() else {}
for x in defs.values():
    for v in x["versions"]:
        sc = SELF_CONTAINED.get(v["id"])
        if sc is not None:
            v["selfContained"] = sc["ok"]
            if not sc["ok"]:
                v["needsContext"] = sc.get("why", "")

payload = {"snapshot": "snapshot of 3 December 2026", "collections": collections, "defs": defs}
OUT.write_text("// Generated by build_data.py. Do not edit by hand.\nwindow.EXPO_DATA = "
               + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n")
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB): {len(collections)} collections, {len(defs)} definitions")
