import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const ATTACKS = [
  ["bit_flip","Bit flip","Pauli-X channel"],["phase_flip","Phase flip","Pauli-Z channel"],
  ["depolarizing","Depolarizing","Random Pauli channel"],["amplitude_damping","Amplitude damping","Kraus channel"],
  ["intercept_resend","Intercept & resend","Projective measurement"],["forgery","State forgery","Random state substitution"],
  ["replay","Replay","Session freshness guard"],["impersonation","Impersonation","Signer identity guard"]
] as const;
const STATES = ["Z+","Z-","X+","X-","Y+","Y-"];
type AttackResult = {
  attack:string;trials:number;attacked_trials:number;detected_attacks:number;undetected_attacks:number;
  false_positives:number;detection_rate:number;detection_rate_95ci:number[];false_positive_rate:number;
  attack_success_rate:number;mean_state_fidelity:number;detection_method:string;seed:number;
  interpretation:string;limitations:string[];
};
type TeleportResult = {measurement:number[];correction:string;fidelity:number};
type HistoryItem = {id:number;attack:string;detection:number;fp:number;time:string};
type CircuitOp = {type:"gate"|"channel"|"measure";name:string;targets:number[];probability?:number;params?:{theta:number}};
type CircuitResult = {n_qubits:number;density_matrix:number[][][];measurement_probabilities:number[];purity:number;von_neumann_entropy_bits:number;trace:number;events:{index:number;type:string;name?:string;targets:number[];outcome?:number;probability?:number}[];limitations:string[]};
type Phase11Result = {attack_type:string;signal_qubits:number;attack_position:number;attack_strength:number|null;repetitions:number;seed:number;mean_fidelity:number;fidelity_min:number;fidelity_max:number;mean_trace_distance:number;mean_signal_purity:number;mean_signal_entropy_bits:number;mean_probe_entropy_bits:number;mean_signal_probe_mutual_information_bits:number;flagged_runs:number;detection_rate:number;detection_rate_wilson_95ci:number[];per_run:{run:number;fidelity:number;trace_distance:number;flagged:boolean}[];attack_events:{index:number;type:string;name?:string;targets:number[]}[];interpretation:string;limitations:string[]};
type Phase12Result = {phase:number;honest_baseline:{trials:number;false_rejection_rate:number;false_rejection_rate_wilson_95ci:number[]};attacked_population:{trials:number;false_acceptance_rate:number;false_acceptance_rate_wilson_95ci:number[]};ranking:{attack:string;stage:string;trials:number;false_acceptances:number;false_acceptance_rate:number}[];limitations:string[]};
type Phase13Result = {phase:number;threshold_results:{threshold:number;false_acceptance_rate:number;false_rejection_rate:number;balanced_error_rate:number;youden_j:number;false_acceptance_rate_wilson_95ci:number[];false_rejection_rate_wilson_95ci:number[]}[];pareto_thresholds:number[];recommended_threshold:{threshold:number;false_acceptance_rate:number;false_rejection_rate:number;balanced_error_rate:number;criterion:string};constrained_recommendation:{threshold:number;false_acceptance_rate:number;false_rejection_rate:number;criterion:string}|null;limitations:string[]};
type Phase14Result = {phase:number;training:{static_threshold:number;adaptive_thresholds:Record<string,number>};holdout:{static_policy:{utility_cost:number;false_acceptance_rate:number;false_rejection_rate:number;attack_trials:number};adaptive_policy:{utility_cost:number;false_acceptance_rate:number;false_rejection_rate:number;attack_trials:number};utility_improvement:number;by_attack:{attack:string;threshold_selected:number;static:{false_acceptance_rate:number;false_rejection_rate:number};adaptive:{false_acceptance_rate:number;false_rejection_rate:number}}[]};limitations:string[]};
type Phase15Result = {phase:number;detector:{algorithm:string;novelty_threshold:number;training_observations:number;known_holdout_observations:number;unknown_holdout_observations:number};known_attack_classification:{samples:number;accuracy:number;macro_f1:number;per_class:{label:string;precision:number;recall:number;f1:number;support:number}[]};unknown_attack_detection:{unknown_family:string;unknown_detection_recall:number;known_false_novelty_rate:number;true_unknowns:number;detected_unknowns:number};configuration:{known_training_families:string[];withheld_unknown_family:string};limitations:string[]};
type Phase16Result = {phase:number;fusion:{confidence_source:string;confidence_interpretation:string;fallback:string;unknown_family_action:string;unknown_detection_recall:number;known_false_novelty_rate:number};policy_comparison:{static:{utility_cost:number;false_acceptance_rate:number;false_rejection_rate:number};adaptive:{utility_cost:number;false_acceptance_rate:number;false_rejection_rate:number};intelligence_guided:{utility_cost:number;false_acceptance_rate:number;false_rejection_rate:number};intelligence_vs_static_utility_improvement:number;intelligence_vs_adaptive_utility_improvement:number;by_family:{attack_family:string;classifier_precision_proxy:number;confidence_gate_passed:boolean;static_threshold:number;adaptive_threshold:number;intelligence_guided_threshold:number;static:{false_acceptance_rate:number};adaptive:{false_acceptance_rate:number};intelligence_guided:{false_acceptance_rate:number}}[]};intelligence_evidence:{known_accuracy:number;known_macro_f1:number};limitations:string[]};
type ProtocolResult = {
  status:string;accepted:boolean;attack:string;attack_stage:string;attack_applied:boolean;
  rejection_stage:string|null;trent_verification:{accepted:boolean;state_fidelity:number;equal_fraction:number;equal_count:number;repetitions:number}|null;
  bob_verification:{accepted:boolean;state_fidelity:number;equal_fraction:number;equal_count:number;repetitions:number}|null;
  teleportation_fidelities:number[];event_log:{step:number;actor:string;event:string}[];limitations:string[];
};
type QDSResult = {
  protocol:string;state:string;security_parameter:number;status:string;accepted:boolean;rejection_stage:string|null;
  verification:{trent:{tests:number;passed:number;all_passed:boolean;joint_ideal_acceptance_probability:number};bob:{tests:number;passed:number;all_passed:boolean;joint_ideal_acceptance_probability:number}};
  resources:{message_qubit_copies_prepared:number;bell_pairs_consumed:number;teleportation_hops:number;swap_tests:number;fresh_qotp_key_bits_simulated:number;key_schedule_note:string};
  teleportation_metadata_checks:{all_consistent:boolean};teleportation_fidelities:number[];
  assumptions_and_limitations:string[];
};
type QDSPhase17Result = {
  phase:number;seed:number;
  configuration:{states:string[];channel_attacks:string[];control_attacks:string[];stages:string[];runs_per_scenario:number;security_parameter:number;channel_attack_trials:number;honest_trials:number;control_attack_trials:number};
  honest_baseline:{trials:number;accepted:number;rejected:number;false_rejection_rate:number;false_rejection_rate_wilson_95ci:number[]};
  quantum_channel_attacks:{trials:number;accepted:number;rejected:number;false_acceptance_rate:number;false_acceptance_rate_wilson_95ci:number[];detection_rate:number;detection_rate_wilson_95ci:number[];scenarios:{attack:string;stage:string;state:string;trials:number;accepted:number;rejected:number;false_accept_rate:number;false_accept_rate_wilson_95ci:number[]}[]};
  classical_control_attacks:{trials:number;accepted:number;rejected:number;bypass_rate:number;bypass_rate_wilson_95ci:number[];scenarios:{attack:string;trials:number;bypass_rate:number;rejection_reasons:Record<string,number>}[]};
  interpretation:string;limitations:string[];
};

type PhaseDAuthResult = {status:string;accepted:boolean;authenticated_transcript:{event_count:number;accepted:boolean;events:{sequence:number;stage:string;accepted:boolean;reason:string}[]};assumptions_and_limitations:string[]};
type PhaseDDensityResult = {phase:string;configuration:{scenario_count:number;probability:number};scenarios:{state:string;channel:string;stage:string;state_fidelity:number;purity:number;von_neumann_entropy_bits:number;minimum_eigenvalue:number}[];limitations:string[]};
type PhaseEStageResult = {stage:string;reference_fidelity:number;trace:number;purity:number;von_neumann_entropy_bits:number;minimum_eigenvalue:number};
type PhaseEResult = {
  phase:string;
  configuration:{single_signal_scenario_count:number;correlated_two_signal_scenario_count:number;stage_probabilities:number[];channels:string[]};
  single_signal_scenarios:{state:string;channel:string;final:PhaseEStageResult;stage_results:PhaseEStageResult[]}[];
  correlated_two_signal_scenarios:{states:string[];channel:string;after_probe:PhaseEStageResult;final:PhaseEStageResult;stage_results:PhaseEStageResult[]}[];
  authentication_interface:{signature_verified:boolean;tamper_rejected:boolean;production_ready:boolean};
  limitations:string[];
};


const pct = (v:number) => (v*100).toFixed(1)+"%";

function Metric({label,value,note}:{label:string;value:string;note:string}) {
  return <article className="metric"><span>{label}</span><strong>{value}</strong><small>{note}</small></article>;
}

export default function App() {
  const [online,setOnline]=useState(false),[apiMessage,setApiMessage]=useState("Checking backend");
  const [active,setActive]=useState("overview"),[attack,setAttack]=useState("intercept_resend"),[state,setState]=useState("Y+");
  const [trials,setTrials]=useState(500),[strength,setStrength]=useState(.35),[basis,setBasis]=useState("Z");
  const [reps,setReps]=useState(64),[threshold,setThreshold]=useState(.9),[seed,setSeed]=useState(7);
  const [result,setResult]=useState<AttackResult|null>(null),[loading,setLoading]=useState(false);
  const [teleport,setTeleport]=useState<TeleportResult|null>(null),[teleLoading,setTeleLoading]=useState(false);
  const [qState,setQState]=useState("X+"),[key,setKey]=useState("1011"),[qotp,setQotp]=useState<{roundtrip_fidelity:number;status:string}|null>(null);
  const [qLoading,setQLoading]=useState(false),[fmax,setFmax]=useState(.1),[lambda,setLambda]=useState(64),[bound,setBound]=useState<number|null>(null);
  const [protocolAttack,setProtocolAttack]=useState("none"),[protocolStage,setProtocolStage]=useState("alice_to_bob");
  const [protocolProbability,setProtocolProbability]=useState(1),[protocolResult,setProtocolResult]=useState<ProtocolResult|null>(null),[protocolLoading,setProtocolLoading]=useState(false);
  const [qdsLambda,setQdsLambda]=useState(4),[qdsAttack,setQdsAttack]=useState("none"),[qdsStage,setQdsStage]=useState("alice_to_bob");
  const [qdsResult,setQdsResult]=useState<QDSResult|null>(null),[qdsLoading,setQdsLoading]=useState(false);
  const [phase17Result,setPhase17Result]=useState<QDSPhase17Result|null>(null),[phase17Loading,setPhase17Loading]=useState(false);
  const [phase17Runs,setPhase17Runs]=useState(5),[phase17Lambda,setPhase17Lambda]=useState(4);
  const [phaseDAuth,setPhaseDAuth]=useState<PhaseDAuthResult|null>(null),[phaseDDensity,setPhaseDDensity]=useState<PhaseDDensityResult|null>(null),[phaseDLoading,setPhaseDLoading]=useState(false);
  const [phaseEResult,setPhaseEResult]=useState<PhaseEResult|null>(null),[phaseELoading,setPhaseELoading]=useState(false);
  const [history,setHistory]=useState<HistoryItem[]>([]),[error,setError]=useState("");
  const [phase12Result,setPhase12Result]=useState<Phase12Result|null>(null),[phase12Loading,setPhase12Loading]=useState(false);
  const [phase13Result,setPhase13Result]=useState<Phase13Result|null>(null),[phase13Loading,setPhase13Loading]=useState(false);
  const [phase14Result,setPhase14Result]=useState<Phase14Result|null>(null),[phase14Loading,setPhase14Loading]=useState(false);
  const [phase15Result,setPhase15Result]=useState<Phase15Result|null>(null),[phase15Loading,setPhase15Loading]=useState(false);
  const [phase16Result,setPhase16Result]=useState<Phase16Result|null>(null),[phase16Loading,setPhase16Loading]=useState(false);
  const [circuitQubits,setCircuitQubits]=useState(2),[circuitOps,setCircuitOps]=useState<CircuitOp[]>([]);
  const [gateTarget,setGateTarget]=useState(0),[channelProbability,setChannelProbability]=useState(.15),[rotationAngle,setRotationAngle]=useState(1.5708);
  const [circuitResult,setCircuitResult]=useState<CircuitResult|null>(null),[circuitLoading,setCircuitLoading]=useState(false);
  const [phase11Qubits,setPhase11Qubits]=useState(2),[phase11State,setPhase11State]=useState("X+"),[phase11Ops,setPhase11Ops]=useState<CircuitOp[]>([]);
  const [phase11Attack,setPhase11Attack]=useState("entangling_probe"),[phase11Position,setPhase11Position]=useState(0),[phase11Target,setPhase11Target]=useState(0);
  const [phase11Strength,setPhase11Strength]=useState(.2),[phase11Repeats,setPhase11Repeats]=useState(20),[phase11Threshold,setPhase11Threshold]=useState(.95);
  const [phase11Result,setPhase11Result]=useState<Phase11Result|null>(null),[phase11Loading,setPhase11Loading]=useState(false);
  const chosen=useMemo(()=>ATTACKS.find(x=>x[0]===attack),[attack]);

  const health=useCallback(async()=>{
    try {const r=await fetch(API+"/api/health");if(!r.ok)throw new Error();const d=await r.json();setOnline(true);setApiMessage(d.service+" · v"+d.version);}
    catch{setOnline(false);setApiMessage("API unavailable · start backend");}
  },[]);
  useEffect(()=>{void health();const id=window.setInterval(()=>void health(),15000);return()=>window.clearInterval(id);},[health]);

  async function request(path:string,body:unknown) {
    const r=await fetch(API+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const d=await r.json();if(!r.ok)throw new Error(d.detail||"Request failed");return d;
  }
  async function runAttack(e:FormEvent) {
    e.preventDefault();setLoading(true);setError("");
    try {
      const d=await request("/api/attack",{attack,state,trials,strength,seed,measurement_basis:basis,verification_repetitions:reps,acceptance_threshold:threshold}) as AttackResult;
      setResult(d);setHistory(h=>[{id:Date.now(),attack:d.attack,detection:d.detection_rate,fp:d.false_positive_rate,time:new Date().toLocaleTimeString()},...h].slice(0,6));
    } catch(err){setError(err instanceof Error?err.message:"API request failed");} finally{setLoading(false);}
  }
  async function runTeleport() {
    setTeleLoading(true);setError("");
    try{setTeleport(await request("/api/teleport",{state,seed}) as TeleportResult);}
    catch(err){setError(err instanceof Error?err.message:"API request failed");}finally{setTeleLoading(false);}
  }
  async function runQotp() {
    setQLoading(true);setError("");
    try{setQotp(await request("/api/qotp/roundtrip",{state:qState,key:key.split("").map(Number)}));}
    catch(err){setError(err instanceof Error?err.message:"API request failed");}finally{setQLoading(false);}
  }
  async function runProtocol(e:FormEvent) {
    e.preventDefault();setProtocolLoading(true);setError("");
    try {
      const d=await request("/api/protocol/run",{
        state,seed,attack:protocolAttack,attack_stage:protocolStage,
        attack_probability:protocolProbability,measurement_basis:basis,
        verification_repetitions:reps,acceptance_threshold:threshold
      }) as ProtocolResult;
      setProtocolResult(d);
    } catch(err) {
      setError(err instanceof Error?err.message:"Protocol request failed");
    } finally {
      setProtocolLoading(false);
    }
  }
  async function runQDS(e:FormEvent) {
    e.preventDefault();setQdsLoading(true);setError("");
    try {
      const d=await request("/api/qds/run",{
        state,security_parameter:qdsLambda,seed,attack:qdsAttack,
        attack_stage:qdsStage,measurement_basis:basis
      }) as QDSResult;
      setQdsResult(d);
    } catch(err) {setError(err instanceof Error?err.message:"QDS protocol simulation failed");}
    finally {setQdsLoading(false);}
  }
  async function runPhase17() {
    setPhase17Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/qds-phase17",{
        states:["Z+","Z-","X+","X-","Y+","Y-"],
        channel_attacks:["bit_flip","phase_flip","depolarizing","amplitude_damping","intercept_resend","forgery"],
        control_attacks:["replay","impersonation","unauthorized_verification","transcript_tamper"],
        stages:["alice_to_bob","bob_to_trent","trent_to_bob"],
        runs_per_scenario:phase17Runs,security_parameter:phase17Lambda,
        seed,measurement_basis:basis
      }) as QDSPhase17Result;
      setPhase17Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 17 evaluation failed");}
    finally {setPhase17Loading(false);}
  }

  async function runPhaseD() {
    setPhaseDLoading(true);setError("");
    try {
      const auth=await request("/api/qds/run-authenticated",{
        state,security_parameter:qdsLambda,seed,attack:qdsAttack,
        attack_stage:qdsStage,measurement_basis:basis
      }) as PhaseDAuthResult;
      const density=await request("/api/evaluation/qds-phase18-density",{
        states:["Z+","Z-","X+","X-","Y+","Y-"],
        channels:["bit_flip","phase_flip","depolarizing","amplitude_damping","phase_damping"],
        stages:["alice_to_bob","bob_to_trent","trent_to_bob"],probability:channelProbability
      }) as PhaseDDensityResult;
      setPhaseDAuth(auth);setPhaseDDensity(density);
    } catch(err) {setError(err instanceof Error?err.message:"Phase D evaluation failed");}
    finally {setPhaseDLoading(false);}
  }

  async function runPhaseE() {
    setPhaseELoading(true);setError("");
    try {
      const d=await request("/api/evaluation/qds-phase19-multihop",{
        states:["Z+","Z-","X+","X-","Y+","Y-"],
        channels:["bit_flip","phase_flip","depolarizing","amplitude_damping","phase_damping"],
        probabilities:[0.05,0.05,0.05],first_state:"X+",second_state:"Y+",seed
      }) as PhaseEResult;
      setPhaseEResult(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase E evaluation failed");}
    finally {setPhaseELoading(false);}
  }

  async function runPhase12() {
    setPhase12Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/phase12",{runs_per_scenario:5,verification_repetitions:64,acceptance_threshold:threshold,seed});
      setPhase12Result(d as Phase12Result);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 12 evaluation failed");}
    finally {setPhase12Loading(false);}
  }
  async function runPhase13() {
    setPhase13Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/phase13",{thresholds:[0.65,0.70,0.75,0.80,0.85,0.90,0.95,0.98],seeds:[seed,seed+1,seed+2],states:["Z+","X+","Y+"],measurement_bases:["X","Y","Z"],attacks:["bit_flip","intercept_resend","forgery"],stages:["alice_to_bob","bob_to_trent","trent_to_bob"],runs_per_scenario:3,verification_repetitions:64,maximum_false_rejection_rate:0.05}) as Phase13Result;
      setPhase13Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 13 optimization failed");}
    finally {setPhase13Loading(false);}
  }

  async function runPhase14() {
    setPhase14Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/phase14",{thresholds:[0.70,0.80,0.90,0.95],training_seeds:[seed+1401,seed+1402],holdout_seeds:[seed+1411,seed+1412],attacks:["bit_flip","intercept_resend","forgery"],states:["X+","Y+"],measurement_bases:["X","Y","Z"],stages:["alice_to_bob","bob_to_trent","trent_to_bob"],runs_per_scenario:1,verification_repetitions:24,false_accept_cost:3}) as Phase14Result;
      setPhase14Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 14 adaptive defense failed");}
    finally {setPhase14Loading(false);}
  }

  async function runPhase15() {
    setPhase15Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/phase15",{attack_families:["bit_flip","phase_flip","depolarizing","amplitude_damping","intercept_resend","forgery"],unknown_attack:"amplitude_damping",training_seeds:[seed+1501,seed+1502],holdout_seeds:[seed+1511,seed+1512],states:["X+","Y+","Z+"],measurement_bases:["X","Y","Z"],stages:["alice_to_bob","bob_to_trent","trent_to_bob"],runs_per_scenario:1,verification_repetitions:24}) as Phase15Result;
      setPhase15Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 15 threat intelligence failed");}
    finally {setPhase15Loading(false);}
  }
  async function runPhase16() {
    setPhase16Loading(true);setError("");
    try {
      const d=await request("/api/evaluation/phase16",{
        attack_families:["bit_flip","phase_flip","depolarizing","amplitude_damping","intercept_resend","forgery"],
        unknown_attack:"amplitude_damping",confidence_floor:0.60,
        thresholds:[0.70,0.80,0.90,0.95],
        intelligence_training_seeds:[seed+1601,seed+1602],
        intelligence_holdout_seeds:[seed+1611,seed+1612],
        policy_training_seeds:[seed+1621,seed+1622],
        policy_holdout_seeds:[seed+1631,seed+1632],
        states:["X+","Y+"],measurement_bases:["X","Y","Z"],
        stages:["alice_to_bob","bob_to_trent","trent_to_bob"],
        runs_per_scenario:1,verification_repetitions:24,false_accept_cost:3
      }) as Phase16Result;
      setPhase16Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 16 fusion evaluation failed");}
    finally {setPhase16Loading(false);}
  }
  async function calcBound(e:FormEvent) {
    e.preventDefault();setError("");
    try{const d=await request("/api/security/false-accept-probability",{f_max:fmax,repetitions:lambda,acceptance_threshold:threshold});setBound(d.false_accept_probability);}
    catch(err){setError(err instanceof Error?err.message:"API request failed");}
  }
  const nav=[["overview","Overview","01"],["attacks","Attack lab","02"],["quantum","Quantum tools","03"],["circuit","Circuit lab","04"],["phase11","Adversarial lab","05"],["protocol","Legacy protocol demo","06"],["qds","Teleportation QDS","07"],["phase17","QDS red team","08"],["phaseD","Phase D research","09"],["phaseE","Phase E multihop","10"],["phase12","Security evaluation","09"],["phase13","Threshold optimizer","10"],["phase14","Adaptive defense","11"],["phase15","Threat intelligence","12"],["phase16","Defense fusion","13"],["security","Security bounds","14"]];

  function addGate(name:string, targets:number[]) {
    setCircuitOps(ops=>[...ops,{type:"gate",name,targets,...(["rx","ry","rz"].includes(name)?{params:{theta:rotationAngle}}:{})}]);setCircuitResult(null);
  }
  function addMeasurement() {
    setCircuitOps(ops=>[...ops,{type:"measure",name:"measure",targets:[gateTarget]}]);setCircuitResult(null);
  }
  function addNoise(name:string) {
    setCircuitOps(ops=>[...ops,{type:"channel",name,targets:[gateTarget],probability:channelProbability}]);setCircuitResult(null);
  }
  async function runCircuit() {
    setCircuitLoading(true);setError("");
    try {
      const d=await request("/api/simulator/density/run",{n_qubits:circuitQubits,initial_bits:Array(circuitQubits).fill(0),operations:circuitOps,seed}) as CircuitResult;
      setCircuitResult(d);
    } catch(err) {setError(err instanceof Error?err.message:"Circuit simulation failed");}
    finally {setCircuitLoading(false);}
  }


  function addPhase11Operation(name:string, targets:number[], type:"gate"|"channel"="gate") {
    const op:CircuitOp=type==="channel"?{type,name,targets,probability:phase11Strength}:{type,name,targets};
    setPhase11Ops(items=>[...items,op]);setPhase11Result(null);
    setPhase11Position(items=>Math.min(items,phase11Ops.length+1));
  }
  async function runPhase11() {
    setPhase11Loading(true);setError("");
    try {
      const d=await request("/api/advanced/circuit-experiment",{
        signal_qubits:phase11Qubits,initial_labels:Array(phase11Qubits).fill(phase11State),
        operations:phase11Ops,attack_type:phase11Attack,attack_position:phase11Position,
        attack_target:phase11Target,attack_strength:phase11Strength,repetitions:phase11Repeats,
        detection_threshold:phase11Threshold,seed
      }) as Phase11Result;
      setPhase11Result(d);
    } catch(err) {setError(err instanceof Error?err.message:"Phase 11 experiment failed");}
    finally {setPhase11Loading(false);}
  }

  return <div className="shell">
    <aside className="sidebar">
      <a className="brand" href="#overview"><span className="brand-icon">Q</span><span><b>Q-SHIELD</b><small>QUANTUM SECURITY LAB</small></span></a>
      <div className="side-label">WORKSPACE</div>
      <nav>{nav.map(([id,label,num])=><button key={id} className={active===id?"nav active":"nav"} onClick={()=>{setActive(id);document.getElementById(id)?.scrollIntoView({behavior:"smooth"});}}><i>{num}</i>{label}</button>)}</nav>
      <div className="side-bottom"><div className="side-label">SYSTEM STATUS</div><p><span className={online?"dot on":"dot"}/>{online?"API connected":"API disconnected"}</p><small>{apiMessage}</small><button className="text-button" onClick={()=>void health()}>↻ Refresh connection</button><div className="version">RESEARCH BUILD 0.4</div></div>
    </aside>
    <main>
      <header className="topbar"><span>RESEARCH ENVIRONMENT <b>/</b> {nav.find(n=>n[0]===active)?.[1]}</span><span className="local"><i/> LOCAL SIMULATION <b className="avatar">QS</b></span></header>
      <section id="overview" className="section">
        <div className="hero"><div><div className="eyebrow">— QUANTUM SIGNATURE SECURITY</div><h1>Adversarial testing.<br/><em>Quantum precision.</em></h1><p>A controlled environment to stress-test quantum-state verification, explore attack surfaces, and measure protocol resilience.</p></div><div className="orbit" aria-hidden="true"><div className="orbit-ring r1"/><div className="orbit-ring r2"/><div className="orbit-center">Q</div><span>|ψ⟩</span><small>X · Y · Z</small></div></div>
        <div className="section-head"><div><small>01 / SYSTEM OVERVIEW</small><h2>Simulation telemetry</h2></div><label>LIVE FROM LOCAL API</label></div>
        <div className="metrics"><Metric label="ATTACK VECTORS" value="08" note="Available experiment models"/><Metric label="TEST STATES" value="06" note="Pauli eigenstate library"/><Metric label="VERIFICATION" value="SWAP" note="Ideal repeated measurement"/><Metric label="ENGINE STATUS" value={online?"ONLINE":"OFFLINE"} note={online?"Backend responding":"Waiting for backend"}/></div>
      </section>

      <section id="attacks" className="section">
        <div className="section-head"><div><small>02 / ADVERSARIAL ANALYSIS</small><h2>Attack simulation lab</h2></div><label>MONTE CARLO EXPERIMENT</label></div>
        <div className="lab-grid">
          <form className="panel" onSubmit={runAttack}>
            <div className="panel-head"><div><small>EXPERIMENT CONFIGURATION</small><h3>Define your attack</h3></div><span className="glyph">⌘</span></div>
            <label>ATTACK VECTOR</label><select value={attack} onChange={e=>setAttack(e.target.value)}>{ATTACKS.map(a=><option key={a[0]} value={a[0]}>{a[1]} — {a[2]}</option>)}</select>
            <div className="fields"><div><label>REFERENCE STATE</label><select value={state} onChange={e=>setState(e.target.value)}>{STATES.map(s=><option key={s}>{s}</option>)}</select></div><div><label>MEASUREMENT BASIS</label><select value={basis} onChange={e=>setBasis(e.target.value)}><option>X</option><option>Y</option><option>Z</option></select></div></div>
            <div className="range-head"><label>ATTACK PROBABILITY</label><b>{pct(strength)}</b></div><input className="range" type="range" min="0" max="1" step=".05" value={strength} onChange={e=>setStrength(+e.target.value)}/><div className="range-ends"><span>0% · NO ATTACK</span><span>100% · EVERY TRIAL</span></div>
            <div className="fields"><div><label>TRIALS</label><input type="number" min="20" max="10000" value={trials} onChange={e=>setTrials(+e.target.value)}/></div><div><label>TEST REPETITIONS</label><input type="number" min="1" max="10000" value={reps} onChange={e=>setReps(+e.target.value)}/></div><div><label>ACCEPTANCE THRESHOLD</label><input type="number" min=".51" max="1" step=".01" value={threshold} onChange={e=>setThreshold(+e.target.value)}/></div><div><label>RANDOM SEED</label><input type="number" value={seed} onChange={e=>setSeed(+e.target.value)}/></div></div>
            <div className="hint"><b>i</b><span>{chosen?.[2]}. Detection is conditional on attack-applied trials; false positives are reported separately.</span></div>
            <button className="primary" disabled={!online||loading}>{loading?"◌ Running experiment…":"Run adversarial experiment ↗"}</button>
          </form>
          <div className="panel result-panel">
            <div className="panel-head"><div><small>EXPERIMENT OUTPUT</small><h3>Verification results</h3></div><span className="chip">{result?"RESULT READY":"AWAITING RUN"}</span></div>
            {result?<><div className="main-result"><label>ATTACK DETECTION RATE</label><strong>{pct(result.detection_rate)}</strong><small>95% CI · {pct(result.detection_rate_95ci[0])} – {pct(result.detection_rate_95ci[1])}</small></div>
              <div className="bar"><div><span>Detection rate</span><b>{pct(result.detection_rate)}</b></div><i><span style={{width:pct(result.detection_rate)}}/></i></div>
              <div className="bar"><div><span>False-positive rate</span><b>{pct(result.false_positive_rate)}</b></div><i className="false"><span style={{width:pct(result.false_positive_rate)}}/></i></div>
              <div className="stats"><div><small>ATTACKED TRIALS</small><b>{result.attacked_trials}</b></div><div><small>UNDETECTED</small><b>{result.undetected_attacks}</b></div><div><small>MEAN FIDELITY</small><b>{result.mean_state_fidelity.toFixed(4)}</b></div><div><small>FALSE POSITIVES</small><b>{result.false_positives}</b></div></div>
              <div className="analyst"><small>ANALYST NOTE</small><p>{result.interpretation}</p><span>Method: {result.detection_method.replace(/_/g," ")} · Seed: {result.seed}</span></div>
            </>:<div className="empty"><div>⌁</div><b>No experiment executed</b><p>Configure an attack vector and run your first simulation to populate this panel with detection statistics.</p></div>}
          </div>
        </div>
        {result&&<div className="notice"><b>MODEL LIMITATIONS</b><span>{result.limitations.join(" ")}</span></div>}
        {error&&<div className="error" role="alert">{error}</div>}
      </section>

      <section id="quantum" className="section">
        <div className="section-head"><div><small>03 / QUANTUM PRIMITIVES</small><h2>Protocol workbench</h2></div><label>IDEAL STATE-VECTOR MODEL</label></div>
        <div className="tools-grid">
          <div className="panel tool"><div className="panel-head"><div><small>TELEPORTATION</small><h3>Quantum state transfer</h3></div><span className="glyph">⟷</span></div><p>Simulate an ideal Bell-pair teleportation circuit and inspect Alice's Bell measurement and Bob's Pauli correction.</p><label>INPUT STATE</label><select value={state} onChange={e=>setState(e.target.value)}>{STATES.map(s=><option key={s}>{s}</option>)}</select><button className="secondary" disabled={!online||teleLoading} onClick={runTeleport}>{teleLoading?"Simulating…":"Simulate teleportation ↗"}</button>
            {teleport&&<div className="tool-output"><div><small>BELL OUTCOME</small><b>|{teleport.measurement.join("")}⟩</b></div><div><small>PAULI CORRECTION</small><b>{teleport.correction}</b></div><div><small>RECOVERED FIDELITY</small><b className="good">{teleport.fidelity.toFixed(8)}</b></div></div>}
          </div>
          <div className="panel tool"><div className="panel-head"><div><small>QUANTUM ONE-TIME PAD</small><h3>Encryption round trip</h3></div><span className="glyph">⌑</span></div><p>Apply the demonstration four-bit enhanced QOTP transform, then decrypt and compare with the original state.</p><label>INPUT STATE</label><select value={qState} onChange={e=>setQState(e.target.value)}>{STATES.map(s=><option key={s}>{s}</option>)}</select><label>FOUR-BIT DEMO KEY</label><input value={key} maxLength={4} onChange={e=>setKey(e.target.value.replace(/[^01]/g,"").slice(0,4))}/><button className="secondary" disabled={!online||qLoading||key.length!==4} onClick={runQotp}>{qLoading?"Validating…":"Run QOTP round trip ↗"}</button>
            {qotp&&<div className="tool-output"><div><small>ROUND-TRIP FIDELITY</small><b>{qotp.roundtrip_fidelity.toFixed(8)}</b></div><div><small>RESULT</small><b className="good">{qotp.status}</b></div></div>}<small className="warning">Demonstration only. Never use prototype keys for real cryptography.</small>
          </div>
        </div>
      </section>


      <section id="circuit" className="section">
        <div className="section-head"><div><small>04 / MULTI-QUBIT SIMULATION</small><h2>Quantum circuit laboratory</h2></div><label>DENSITY-MATRIX ENGINE · PHASE 9</label></div>
        <div className="circuit-layout">
          <div className="panel tool">
            <div className="panel-head"><div><small>CIRCUIT DESIGNER</small><h3>Build an experiment</h3></div><span className="glyph">⌁</span></div>
            <label>REGISTER SIZE</label>
            <select value={circuitQubits} onChange={e=>{setCircuitQubits(+e.target.value);setCircuitOps([]);setCircuitResult(null);setGateTarget(0);}}><option value={1}>1 qubit</option><option value={2}>2 qubits</option><option value={3}>3 qubits</option><option value={4}>4 qubits</option></select>
            <label>GATE TARGET</label>
            <select value={gateTarget} onChange={e=>setGateTarget(+e.target.value)}>{Array.from({length:circuitQubits},(_,i)=><option key={i} value={i}>Qubit {i}</option>)}</select>
            <div className="gate-palette">{["h","x","y","z","rx","ry","rz"].map(g=><button type="button" key={g} onClick={()=>addGate(g,[gateTarget])}>{g.toUpperCase()}</button>)}</div>
            <div className="range-head"><label>ROTATION ANGLE · RX / RY / RZ</label><b>{rotationAngle.toFixed(2)} rad</b></div><input className="range" type="range" min="-6.2832" max="6.2832" step=".1" value={rotationAngle} onChange={e=>setRotationAngle(+e.target.value)}/>
            <button type="button" className="measure-button" onClick={addMeasurement}>＋ Add measurement on q{gateTarget}</button>
            <label>TWO-QUBIT GATES · TARGETS Q0 AND Q1</label>
            <div className="gate-palette">{["cnot","cz","swap"].map(g=><button type="button" key={g} disabled={circuitQubits<2} onClick={()=>addGate(g,[0,1])}>{g.toUpperCase()}</button>)}</div>
            <label>ADD NOISE · TARGET QUBIT {gateTarget}</label>
            <select onChange={e=>{if(e.target.value)addNoise(e.target.value);e.target.value="";}} defaultValue=""><option value="" disabled>Add noise channel…</option><option value="bit_flip">Bit flip</option><option value="phase_flip">Phase flip</option><option value="depolarizing">Depolarizing</option><option value="amplitude_damping">Amplitude damping</option><option value="phase_damping">Phase damping</option></select>
            <div className="range-head"><label>NOISE PROBABILITY</label><b>{pct(channelProbability)}</b></div>
            <input className="range" type="range" min="0" max="1" step=".05" value={channelProbability} onChange={e=>setChannelProbability(+e.target.value)}/>
            <div className="circuit-actions"><button type="button" className="secondary" onClick={()=>{setCircuitOps([]);setCircuitResult(null);}}>Clear circuit</button><button type="button" className="primary" disabled={!online||circuitLoading} onClick={runCircuit}>{circuitLoading?"Simulating…":"Run circuit ↗"}</button></div>
          </div>
          <div className="panel circuit-view">
            <div className="panel-head"><div><small>LIVE CIRCUIT CANVAS</small><h3>{circuitQubits}-qubit register</h3></div><span className="chip">{circuitOps.length} OPERATIONS</span></div>
            <div className="circuit-wires">{Array.from({length:circuitQubits},(_,q)=><div className="wire-row" key={q}><b>q{q}</b><div className="wire-line"><span>|0⟩</span>{circuitOps.map((op,i)=>op.targets.includes(q)?<i className={op.type==="channel"?"noise-gate":"gate-block"} key={i}>{op.type==="channel"?"∿":op.type==="measure"?"M":op.name.toUpperCase()}</i>:<i className="wire-empty" key={i}/>)}<span className="wire-end">→</span></div></div>)}</div>
            <div className="operation-list"><small>OPERATION SEQUENCE</small>{circuitOps.length?circuitOps.map((op,i)=><div className="operation-row" key={i}><span>{String(i+1).padStart(2,"0")}</span><b>{op.type==="channel"?"NOISE · ":op.type==="measure"?"MEASURE · ":""}{op.name.toUpperCase()}</b><small>q{op.targets.join(", q")}{op.probability!==undefined?" · p="+op.probability:""}</small><button type="button" aria-label={"Remove operation "+(i+1)} onClick={()=>{setCircuitOps(items=>items.filter((_,j)=>j!==i));setCircuitResult(null);}}>×</button></div>):<p className="empty-inline">Choose gates from the palette to construct your circuit.</p>}</div>
          </div>
        </div>
        {circuitResult&&<div className="panel circuit-output">
          <div className="panel-head"><div><small>SIMULATION OUTPUT</small><h3>Density matrix and state metrics</h3></div><span className="chip">TRACE {circuitResult.trace.toFixed(4)}</span></div>
          <div className="circuit-metrics"><div><small>PURITY</small><b>{circuitResult.purity.toFixed(6)}</b></div><div><small>VON NEUMANN ENTROPY</small><b>{circuitResult.von_neumann_entropy_bits.toFixed(5)} bits</b></div><div><small>DIMENSION</small><b>{circuitResult.n_qubits} qubits · {2**circuitResult.n_qubits}×{2**circuitResult.n_qubits}</b></div></div>
          <label>COMPUTATIONAL-BASIS PROBABILITIES</label>
          <div className="probability-grid">{circuitResult.measurement_probabilities.map((p,i)=><div key={i}><span>|{i.toString(2).padStart(circuitQubits,"0")}⟩</span><i><b style={{width:pct(p)}}/></i><strong>{pct(p)}</strong></div>)}</div>
          <label>DENSITY MATRIX · MAGNITUDE</label>
          <div className="matrix-grid" style={{gridTemplateColumns:"repeat("+circuitResult.density_matrix.length+", minmax(0,1fr))"}}>{circuitResult.density_matrix.flatMap((row,i)=>row.map((cell,j)=>{const mag=Math.hypot(cell[0],cell[1]);return <div key={i+"-"+j} title={"ρ["+i+","+j+"] = "+cell[0].toFixed(4)+(cell[1]>=0?"+":"")+cell[1].toFixed(4)+"i"} style={{background:"rgba(98,216,209,"+(Math.min(1,mag)*.8+.06)+")"}}>{mag.toFixed(2)}</div>}))}</div>
          <div className="notice"><b>MODEL LIMITATIONS</b><span>{circuitResult.limitations.join(" ")}</span></div>
        </div>}
      </section>


      <section id="phase11" className="section">
        <div className="section-head"><div><small>05 / ADVERSARIAL CIRCUIT ANALYSIS</small><h2>Advanced quantum attack playground</h2></div><label>IDEAL VS ATTACKED EXECUTION</label></div>
        <div className="phase11-layout">
          <div className="panel tool">
            <div className="panel-head"><div><small>EXPERIMENT DESIGN</small><h3>Configure the signal circuit</h3></div><span className="glyph">⌘</span></div>
            <label>SIGNAL REGISTER</label>
            <select value={phase11Qubits} onChange={e=>{setPhase11Qubits(+e.target.value);setPhase11Ops([]);setPhase11Target(0);setPhase11Position(0);setPhase11Result(null);}}>{[1,2,3,4].map(n=><option key={n} value={n}>{n} signal qubit{n>1?"s":""} + probe ancilla</option>)}</select>
            <label>INITIAL STATE FOR EACH SIGNAL QUBIT</label>
            <select value={phase11State} onChange={e=>{setPhase11State(e.target.value);setPhase11Result(null);}}>{STATES.map(v=><option key={v}>{v}</option>)}</select>
            <label>SELECT GATE TARGET</label>
            <select value={phase11Target} onChange={e=>setPhase11Target(+e.target.value)}>{Array.from({length:phase11Qubits},(_,i)=><option key={i} value={i}>Qubit {i}</option>)}</select>
            <div className="gate-palette">{["h","x","y","z"].map(g=><button type="button" key={g} onClick={()=>addPhase11Operation(g,[phase11Target])}>{g.toUpperCase()}</button>)}{phase11Qubits>1&&<button type="button" onClick={()=>addPhase11Operation("cnot",[0,1])}>CNOT 0→1</button>}</div>
            <label>ADD CHANNEL TO SELECTED SIGNAL QUBIT</label>
            <select defaultValue="" onChange={e=>{if(e.target.value)addPhase11Operation(e.target.value,[phase11Target],"channel");e.target.value="";}}><option value="" disabled>Choose noise channel…</option>{["bit_flip","phase_flip","depolarizing","amplitude_damping","phase_damping"].map(v=><option key={v} value={v}>{v.replace(/_/g," ")}</option>)}</select>
            <div className="operation-list"><small>SIGNAL CIRCUIT · {phase11Ops.length} OPERATIONS</small>{phase11Ops.length?phase11Ops.map((op,i)=><div className="operation-row" key={i}><span>{String(i+1).padStart(2,"0")}</span><b>{op.type==="channel"?"NOISE · ":""}{op.name.toUpperCase()}</b><small>q{op.targets.join(", q")}</small><button type="button" onClick={()=>{setPhase11Ops(items=>items.filter((_,j)=>j!==i));setPhase11Position(p=>Math.min(p,Math.max(0,phase11Ops.length-1)));setPhase11Result(null);}}>×</button></div>):<p className="empty-inline">Add gates to create the signal circuit. An empty circuit is also valid.</p>}</div>
          </div>
          <div className="panel tool">
            <div className="panel-head"><div><small>ATTACK INJECTION</small><h3>Choose adversarial strategy</h3></div><span className="glyph">⚡</span></div>
            <label>ATTACK MODEL</label>
            <select value={phase11Attack} onChange={e=>{setPhase11Attack(e.target.value);setPhase11Result(null);}}>{[["entangling_probe","Entangling ancilla probe"],["bit_flip","Bit-flip channel"],["phase_flip","Phase-flip channel"],["depolarizing","Depolarizing channel"],["amplitude_damping","Amplitude damping"],["phase_damping","Phase damping"],["coherent_rotation","Coherent RZ rotation"]].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select>
            <label>INSERT ATTACK AFTER OPERATION</label>
            <input type="number" min="0" max={phase11Ops.length} value={phase11Position} onChange={e=>setPhase11Position(Math.max(0,Math.min(phase11Ops.length,+e.target.value)))}/>
            <small className="field-note">0 = before the first operation; {phase11Ops.length} = after the final operation.</small>
            {phase11Attack==="entangling_probe"?<div className="hint"><b>↗</b><span>Fixed CNOT interaction. The probe begins in |0⟩ and couples to the selected signal qubit; no attack-strength parameter applies.</span></div>:<><div className="range-head"><label>{phase11Attack==="coherent_rotation"?"ROTATION ANGLE":"ATTACK PROBABILITY"}</label><b>{phase11Attack==="coherent_rotation"?phase11Strength.toFixed(2)+" rad":pct(phase11Strength)}</b></div><input className="range" type="range" min="0" max={phase11Attack==="coherent_rotation"?6.2832:1} step=".05" value={phase11Strength} onChange={e=>setPhase11Strength(+e.target.value)}/></>}
            <label>REPEATED RUNS</label><input type="number" min="1" max="200" value={phase11Repeats} onChange={e=>setPhase11Repeats(Math.max(1,Math.min(200,+e.target.value)))}/>
            <div className="range-head"><label>FIDELITY FLAG THRESHOLD</label><b>{pct(phase11Threshold)}</b></div>
            <input className="range" type="range" min=".51" max="1" step=".01" value={phase11Threshold} onChange={e=>setPhase11Threshold(+e.target.value)}/>
            <div className="hint"><b>i</b><span>Each attacked run includes a separate probe ancilla. The engine traces it out before comparing the signal state with the ideal reference.</span></div>
            <button className="primary" disabled={!online||phase11Loading} onClick={runPhase11}>{phase11Loading?"Running adversarial trials…":"Run ideal vs attacked comparison ↗"}</button>
          </div>
        </div>
        {phase11Result&&<div className="panel phase11-results">
          <div className="panel-head"><div><small>PHASE 11 EXPERIMENT REPORT</small><h3>{phase11Result.attack_type.replace(/_/g," ").toUpperCase()}</h3></div><span className="chip">{phase11Result.repetitions} RUNS · SEED {phase11Result.seed}</span></div>
          <div className="phase11-metrics">
            <div><small>MEAN STATE FIDELITY</small><b>{phase11Result.mean_fidelity.toFixed(5)}</b></div>
            <div><small>TRACE DISTANCE</small><b>{phase11Result.mean_trace_distance.toFixed(5)}</b></div>
            <div><small>SIGNAL PURITY</small><b>{phase11Result.mean_signal_purity.toFixed(5)}</b></div>
            <div><small>SIGNAL ENTROPY</small><b>{phase11Result.mean_signal_entropy_bits.toFixed(4)} bits</b></div>
            <div><small>PROBE ENTROPY</small><b>{phase11Result.mean_probe_entropy_bits.toFixed(4)} bits</b></div>
            <div><small>SIGNAL–PROBE MUTUAL INFO</small><b>{phase11Result.mean_signal_probe_mutual_information_bits.toFixed(4)} bits</b></div>
          </div>
          <div className="phase11-detection"><div><div><small>THRESHOLD-FLAGGED RUNS · NOT PROTOCOL DETECTION</small><b>{phase11Result.flagged_runs}/{phase11Result.repetitions} · {pct(phase11Result.detection_rate)}</b></div><small>WILSON 95% CI: {pct(phase11Result.detection_rate_wilson_95ci[0])} – {pct(phase11Result.detection_rate_wilson_95ci[1])}</small></div><i><b style={{width:pct(phase11Result.detection_rate)}}/></i></div>
          <label>PER-RUN FIDELITY</label>
          <div className="phase11-runs">{phase11Result.per_run.map(run=><div key={run.run} title={"Run "+run.run+" · fidelity "+run.fidelity.toFixed(5)}><span>{run.run}</span><i><b style={{width:pct(run.fidelity)}}/></i><strong>{run.fidelity.toFixed(3)}</strong></div>)}</div>
          <div className="analyst"><small>INTERPRETATION</small><p>{phase11Result.interpretation}</p></div>
          <div className="notice"><b>MODEL LIMITATIONS</b><span>{phase11Result.limitations.join(" ")}</span></div>
        </div>}
      </section>

      <section id="protocol" className="section">
        <div className="section-head"><div><small>06 / END-TO-END WORKFLOW</small><h2>Alice · Bob · Trent protocol</h2></div><label>ARBITRATED SIGNATURE DEMO</label></div>
        <div className="tools-grid">
          <form className="panel tool" onSubmit={runProtocol}>
            <div className="panel-head"><div><small>PROTOCOL EXPERIMENT</small><h3>Configure a signature run</h3></div><span className="glyph">⇄</span></div>
            <p>Run Alice's message preparation, Bob's teleportation relay, Trent's arbitrator check, and Bob's final verification.</p>
            <label>MESSAGE STATE</label><select value={state} onChange={e=>setState(e.target.value)}>{STATES.map(s=><option key={s}>{s}</option>)}</select>
            <label>ADVERSARIAL SCENARIO</label><select value={protocolAttack} onChange={e=>setProtocolAttack(e.target.value)}>{[["none","No attack"],["bit_flip","Bit flip"],["phase_flip","Phase flip"],["depolarizing","Depolarizing"],["amplitude_damping","Amplitude damping"],["intercept_resend","Intercept and resend"],["forgery","Forgery"],["replay","Replay guard"],["impersonation","Impersonation guard"]].map(([v,l])=><option value={v} key={v}>{l}</option>)}</select>
            {protocolAttack!=="none"&&protocolAttack!=="replay"&&protocolAttack!=="impersonation"&&<><label>ATTACK INJECTION STAGE</label><select value={protocolStage} onChange={e=>setProtocolStage(e.target.value)}><option value="alice_to_bob">Alice → Bob</option><option value="bob_to_trent">Bob → Trent</option><option value="trent_to_bob">Trent → Bob</option></select><div className="range-head"><label>ATTACK PROBABILITY</label><b>{pct(protocolProbability)}</b></div><input className="range" type="range" min="0" max="1" step=".05" value={protocolProbability} onChange={e=>setProtocolProbability(+e.target.value)}/></>}
            <div className="fields"><div><label>VERIFICATION REPETITIONS</label><input type="number" min="1" max="10000" value={reps} onChange={e=>setReps(+e.target.value)}/></div><div><label>ACCEPTANCE THRESHOLD</label><input type="number" min=".51" max="1" step=".01" value={threshold} onChange={e=>setThreshold(+e.target.value)}/></div></div>
            <button className="primary" disabled={!online||protocolLoading}>{protocolLoading?"Running protocol…":"Execute full protocol ↗"}</button>
          </form>
          <div className="panel tool protocol-result">
            <div className="panel-head"><div><small>PROTOCOL OUTCOME</small><h3>{protocolResult?protocolResult.status:"Awaiting execution"}</h3></div><span className="chip">{protocolResult?(protocolResult.accepted?"ACCEPTED":"REJECTED"):"NO RUN"}</span></div>
            {protocolResult?<><div className="protocol-checks">
              <div><small>TRENT VERIFICATION</small><b className={protocolResult.trent_verification?.accepted?"good":"bad"}>{protocolResult.trent_verification?protocolResult.trent_verification.accepted?"PASS":"REJECT":"NOT REACHED"}</b>{protocolResult.trent_verification&&<span>Fidelity {protocolResult.trent_verification.state_fidelity.toFixed(4)} · {protocolResult.trent_verification.equal_count}/{protocolResult.trent_verification.repetitions}</span>}</div>
              <div><small>BOB VERIFICATION</small><b className={protocolResult.bob_verification?.accepted?"good":"bad"}>{protocolResult.bob_verification?protocolResult.bob_verification.accepted?"PASS":"REJECT":"NOT REACHED"}</b>{protocolResult.bob_verification&&<span>Fidelity {protocolResult.bob_verification.state_fidelity.toFixed(4)} · {protocolResult.bob_verification.equal_count}/{protocolResult.bob_verification.repetitions}</span>}</div>
            </div>
            <div className="timeline">{protocolResult.event_log.map((event)=><div className="timeline-item" key={event.step}><i>{String(event.step).padStart(2,"0")}</i><div><b>{event.actor}</b><p>{event.event}</p></div></div>)}</div>
            <div className="notice"><b>LIMITATIONS</b><span>{protocolResult.limitations.join(" ")}</span></div>
            </>:<div className="empty"><div>⇄</div><b>No protocol run yet</b><p>Execute the honest flow first, then inject attacks at each transfer boundary to observe where verification rejects.</p></div>}
          </div>
        </div>
      </section>


      <section id="qds" className="section">
        <div className="section-head"><div><small>07 / PHASE B · PUBLISHED TELEPORTATION-QOTP CONSTRUCTION</small><h2>Teleportation-based QDS protocol</h2></div><label>ALICE → BOB → TRENT → BOB</label></div>
        <div className="tools-grid">
          <form className="panel tool" onSubmit={runQDS}>
            <div className="panel-head"><div><small>ARBITRATED QDS SIMULATOR</small><h3>Configure protocol execution</h3></div><span className="glyph">⇄</span></div>
            <p>Logical single-qubit-message model based on Xu et al. (Entropy, 2026). Trent and Bob each perform λ one-shot swap tests; all selected tests must pass.</p>
            <label>MESSAGE STATE</label><select value={state} onChange={e=>setState(e.target.value)}>{STATES.map(s=><option key={s}>{s}</option>)}</select>
            <label>SECURITY PARAMETER · λ</label><input type="number" min="1" max="16" value={qdsLambda} onChange={e=>setQdsLambda(Math.max(1,Math.min(16,+e.target.value)))}/>
            <label>CHANNEL ATTACK</label><select value={qdsAttack} onChange={e=>setQdsAttack(e.target.value)}>{[["none","Honest execution"],["bit_flip","Bit flip (Pauli X)"],["phase_flip","Phase flip (Pauli Z)"],["depolarizing","Random Pauli"],["amplitude_damping","Amplitude damping"],["intercept_resend","Intercept and resend"],["forgery","Random-state substitution"]].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select>
            <label>ATTACK STAGE</label><select value={qdsStage} onChange={e=>setQdsStage(e.target.value)}><option value="alice_to_bob">Alice → Bob</option><option value="bob_to_trent">Bob → Trent</option><option value="trent_to_bob">Trent → Bob</option></select>
            <label>INTERCEPT / RESEND BASIS</label><select value={basis} onChange={e=>setBasis(e.target.value)}><option>X</option><option>Y</option><option>Z</option></select>
            <label>REPRODUCIBLE RANDOM SEED</label><input type="number" value={seed} onChange={e=>setSeed(+e.target.value)}/>
            <div className="hint"><b>i</b><span>Fresh seeded keys model an ideal pre-shared key pool. QKD and authenticated classical channels are not implemented. This is a research simulation, not production cryptography.</span></div>
            <button className="primary" disabled={!online||qdsLoading}>{qdsLoading?"Executing QDS protocol…":"Run teleportation QDS ↗"}</button>
          </form>
          <div className="panel tool protocol-result">
            <div className="panel-head"><div><small>QDS VERIFICATION OUTCOME</small><h3>{qdsResult?qdsResult.status:"Awaiting execution"}</h3></div><span className="chip">{qdsResult?(qdsResult.accepted?"ACCEPTED":"REJECTED"):"NO RUN"}</span></div>
            {qdsResult?<>
              <div className="protocol-checks">
                <div><small>TRENT · INTERMEDIATE CHECK</small><b className={qdsResult.verification.trent.all_passed?"good":"bad"}>{qdsResult.verification.trent.passed}/{qdsResult.verification.trent.tests} PASSED</b><span>Joint ideal pass probability {qdsResult.verification.trent.joint_ideal_acceptance_probability.toExponential(3)}</span></div>
                <div><small>BOB · FINAL CHECK</small><b className={qdsResult.verification.bob.all_passed?"good":"bad"}>{qdsResult.verification.bob.passed}/{qdsResult.verification.bob.tests} PASSED</b><span>Joint ideal pass probability {qdsResult.verification.bob.joint_ideal_acceptance_probability.toExponential(3)}</span></div>
              </div>
              <div className="stats">
                <div><small>MESSAGE COPIES</small><b>{qdsResult.resources.message_qubit_copies_prepared}</b></div>
                <div><small>BELL PAIRS</small><b>{qdsResult.resources.bell_pairs_consumed}</b></div>
                <div><small>TELEPORTATIONS</small><b>{qdsResult.resources.teleportation_hops}</b></div>
                <div><small>SWAP TEST SHOTS</small><b>{qdsResult.resources.swap_tests}</b></div>
              </div>
              <div className="analyst"><small>TELEPORTATION METADATA</small><p>{qdsResult.teleportation_metadata_checks.all_consistent?"All encrypted Bell-outcome records matched the decrypted Bell measurements.":"One or more teleportation metadata checks failed."}</p><span>Teleportation recovery fidelities: {qdsResult.teleportation_fidelities.map(v=>v.toFixed(6)).join(" · ")}</span></div>
              <div className="notice"><b>SIMULATION ASSUMPTIONS</b><span>{qdsResult.assumptions_and_limitations.join(" ")}</span></div>
            </>:<div className="empty"><div>⇄</div><b>No QDS execution yet</b><p>Run the honest protocol first. Then test channel attacks across the three teleportation stages and compare verifier outcomes.</p></div>}
          </div>
        </div>
        {error&&<div className="error" role="alert">{error}</div>}
      </section>


      <section id="phase17" className="section">
        <div className="section-head"><div><small>08 / PHASE C · QDS RED TEAM EVALUATION</small><h2>Adversarial testing and security metrics</h2></div><label>QUANTUM CHANNEL ≠ CLASSICAL CONTROL</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>PHASE 17 · REPRODUCIBLE EXPERIMENT MATRIX</small><h3>Evaluate honest, attacked and control-plane populations</h3></div><span className="chip">{phase17Result?"REPORT READY":"READY TO RUN"}</span></div>
          <p>Runs all six Pauli eigenstates across six quantum-channel attacks and three teleportation boundaries. Replay, impersonation, unauthorized verification and transcript tampering are evaluated separately using an HMAC transcript fixture. These populations are never pooled.</p>
          <div className="fields">
            <div><label>RUNS PER SCENARIO</label><input type="number" min="1" max="20" value={phase17Runs} onChange={e=>setPhase17Runs(Math.max(1,Math.min(20,+e.target.value)))}/></div>
            <div><label>SECURITY PARAMETER · λ</label><input type="number" min="1" max="16" value={phase17Lambda} onChange={e=>setPhase17Lambda(Math.max(1,Math.min(16,+e.target.value)))}/></div>
          </div>
          <div className="hint"><b>i</b><span>Default matrix: 6 states × 6 channel attacks × 3 stages, plus honest baseline and separate classical-control tests. Wilson intervals quantify finite-run uncertainty, not cryptographic guarantees.</span></div>
          <button className="primary" disabled={!online||phase17Loading} onClick={()=>void runPhase17()}>{phase17Loading?"Running QDS attack matrix…":"Run Phase C adversarial evaluation ↗"}</button>
          {phase17Result&&<>
            <div className="metrics">
              <Metric label="HONEST FALSE REJECTION" value={pct(phase17Result.honest_baseline.false_rejection_rate)} note={phase17Result.honest_baseline.rejected+"/"+phase17Result.honest_baseline.trials+" rejected · 95% Wilson CI "+phase17Result.honest_baseline.false_rejection_rate_wilson_95ci.map(pct).join("–")}/>
              <Metric label="QUANTUM FALSE ACCEPTANCE" value={pct(phase17Result.quantum_channel_attacks.false_acceptance_rate)} note={phase17Result.quantum_channel_attacks.accepted+"/"+phase17Result.quantum_channel_attacks.trials+" accepted · 95% Wilson CI "+phase17Result.quantum_channel_attacks.false_acceptance_rate_wilson_95ci.map(pct).join("–")}/>
              <Metric label="QUANTUM ATTACK DETECTION" value={pct(phase17Result.quantum_channel_attacks.detection_rate)} note={phase17Result.quantum_channel_attacks.rejected+"/"+phase17Result.quantum_channel_attacks.trials+" rejected"}/>
              <Metric label="CONTROL-PLANE BYPASS" value={pct(phase17Result.classical_control_attacks.bypass_rate)} note={phase17Result.classical_control_attacks.accepted+"/"+phase17Result.classical_control_attacks.trials+" bypasses · HMAC fixture"}/>
            </div>
            <div className="analyst"><small>QUANTUM ATTACK RESULTS · FALSE ACCEPTANCE BY ATTACK / STAGE / STATE</small>
              <div className="history">
                <div className="history-row history-head"><span>ATTACK</span><span>STAGE</span><span>STATE</span><span>FAR</span></div>
                {phase17Result.quantum_channel_attacks.scenarios.slice().sort((a,b)=>b.false_accept_rate-a.false_accept_rate).slice(0,18).map((row,i)=><div className="history-row" key={row.attack+row.stage+row.state+i}><b>{row.attack.replace(/_/g," ")}</b><span>{row.stage.replace(/_/g," ")}</span><span>{row.state}</span><strong>{pct(row.false_accept_rate)}</strong></div>)}
              </div>
            </div>
            <div className="analyst"><small>CLASSICAL CONTROL-PLANE GUARDS · REPORTED SEPARATELY</small>
              <div className="history">
                <div className="history-row history-head"><span>ATTACK</span><span>TRIALS</span><span>BYPASS</span><span>REJECTION REASON</span></div>
                {phase17Result.classical_control_attacks.scenarios.map(row=><div className="history-row" key={row.attack}><b>{row.attack.replace(/_/g," ")}</b><span>{row.trials}</span><strong>{pct(row.bypass_rate)}</strong><span>{Object.keys(row.rejection_reasons).join(", ")}</span></div>)}
              </div>
            </div>
            <div className="notice"><b>STATISTICAL INTERPRETATION</b><span>{phase17Result.interpretation}</span></div>
            <div className="notice"><b>MODEL LIMITATIONS</b><span>{phase17Result.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>


      <section id="phaseD" className="section">
        <div className="section-head"><div><small>09 / PHASE D · AUTHENTICATED QDS + DENSITY CHANNELS</small><h2>Transcript integrity and quantum noise</h2></div><label>CONTROL PLANE ≠ QUANTUM CHANNEL</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>AUTHENTICATED EXECUTION</small><h3>Bind protocol metadata to a fresh ordered transcript</h3></div><span className="chip">{phaseDAuth?.authenticated_transcript.accepted?"TRANSCRIPT VERIFIED":"READY TO RUN"}</span></div>
          <p>Runs the selected QDS instance, authenticates each metadata check with HMAC-SHA256, and gates acceptance on strict session and sequence verification. The key and verifier are deterministic, in-memory research fixtures only.</p>
          <button className="primary" disabled={!online||phaseDLoading} onClick={()=>void runPhaseD()}>{phaseDLoading?"Running Phase D experiments…":"Run authenticated QDS + density matrix matrix ↗"}</button>
          {phaseDAuth&&<div className="metrics">
            <Metric label="QDS RESULT" value={phaseDAuth.status} note={phaseDAuth.accepted?"Protocol and transcript accepted":"Protocol or transcript rejected"}/>
            <Metric label="AUTHENTICATED EVENTS" value={String(phaseDAuth.authenticated_transcript.event_count)} note={phaseDAuth.authenticated_transcript.accepted?"All ordered HMAC checks passed":"At least one event failed authentication"}/>
          </div>}
          {phaseDDensity&&<>
            <div className="analyst"><small>DENSITY-MATRIX CHANNEL RESULTS · EXACT KRAUS MAPS</small>
              <div className="metrics">
                <Metric label="SCENARIOS" value={String(phaseDDensity.configuration.scenario_count)} note="6 states × 5 channels × 3 boundaries"/>
                <Metric label="MEAN STATE FIDELITY" value={pct(phaseDDensity.scenarios.reduce((s,x)=>s+x.state_fidelity,0)/Math.max(1,phaseDDensity.scenarios.length))} note="Across exact density-matrix scenarios"/>
                <Metric label="MINIMUM EIGENVALUE" value={Math.min(...phaseDDensity.scenarios.map(x=>x.minimum_eigenvalue)).toFixed(5)} note="Numerical positivity diagnostic"/>
              </div>
              <div className="history">
                <div className="history-row history-head"><span>STATE</span><span>CHANNEL</span><span>BOUNDARY</span><span>FIDELITY</span></div>
                {phaseDDensity.scenarios.slice(0,18).map((row,i)=><div className="history-row" key={row.state+row.channel+row.stage+i}><b>{row.state}</b><span>{row.channel.replace(/_/g," ")}</span><span>{row.stage.replace(/_/g," ")}</span><strong>{pct(row.state_fidelity)}</strong></div>)}
              </div>
            </div>
            <div className="notice"><b>MODEL LIMITATIONS</b><span>{phaseDDensity.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="phaseE" className="section">
        <div className="section-head"><div><small>10 / PHASE E · SEQUENTIAL MULTI-HOP + CORRELATED PROBES</small><h2>Composed quantum-channel research</h2></div><label>THREE-HOP DENSITY PROPAGATION</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>END-TO-END CHANNEL COMPOSITION</small><h3>Propagate density matrices across all protocol boundaries</h3></div><span className="chip">{phaseEResult?"RESULTS READY":"READY TO RUN"}</span></div>
          <p>Composes each selected CPTP channel sequentially across Alice → Bob → Trent → Bob. A separate two-signal experiment applies a shared-ancilla CNOT probe before the same three-hop channel pipeline. Authentication/key-management interfaces are self-tested with a demo adapter.</p>
          <button className="primary" disabled={!online||phaseELoading} onClick={()=>void runPhaseE()}>{phaseELoading?"Running Phase E experiments…":"Run multi-hop + correlated probe matrix ↗"}</button>
          {phaseEResult&&<>
            <div className="metrics">
              <Metric label="SINGLE-SIGNAL PATHS" value={String(phaseEResult.configuration.single_signal_scenario_count)} note="Six Pauli states × five channels"/>
              <Metric label="CORRELATED TWO-SIGNAL PATHS" value={String(phaseEResult.configuration.correlated_two_signal_scenario_count)} note="Shared-ancilla probe, separate population"/>
              <Metric label="AUTH INTERFACE" value={phaseEResult.authentication_interface.signature_verified&&phaseEResult.authentication_interface.tamper_rejected?"SELF-TEST PASS":"SELF-TEST FAIL"} note="Valid HMAC accepted; modified payload rejected"/>
            </div>
            <div className="analyst"><small>SEQUENTIAL SINGLE-SIGNAL RESULTS · FINAL HOP</small>
              <div className="history">
                <div className="history-row history-head"><span>STATE</span><span>CHANNEL</span><span>FINAL FIDELITY</span><span>PURITY</span></div>
                {phaseEResult.single_signal_scenarios.slice(0,15).map((row,i)=><div className="history-row" key={row.state+row.channel+i}><b>{row.state}</b><span>{row.channel.replace(/_/g," ")}</span><strong>{pct(row.final.reference_fidelity)}</strong><span>{row.final.purity.toFixed(4)}</span></div>)}
              </div>
            </div>
            <div className="analyst"><small>CORRELATED TWO-SIGNAL PROBE · COMPOSED THREE-HOP RESULTS</small>
              <div className="history">
                <div className="history-row history-head"><span>INPUT PAIR</span><span>CHANNEL</span><span>FINAL FIDELITY</span><span>ENTROPY</span></div>
                {phaseEResult.correlated_two_signal_scenarios.map((row,i)=><div className="history-row" key={row.channel+i}><b>{row.states.join(" / ")}</b><span>{row.channel.replace(/_/g," ")}</span><strong>{pct(row.final.reference_fidelity)}</strong><span>{row.final.von_neumann_entropy_bits.toFixed(4)} bits</span></div>)}
              </div>
            </div>
            <div className="notice"><b>RESEARCH LIMITATIONS</b><span>{phaseEResult.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="phase12" className="section">
        <div className="section-head"><div><small>07 / PHASE 12 · PROTOCOL-LEVEL EVALUATION</small><h2>Security evaluation engine</h2></div><label>END-TO-END VERIFIER DECISIONS</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>REPRODUCIBLE TEST MATRIX</small><h3>Measure false acceptance and false rejection</h3></div><span className="chip">{phase12Result?"REPORT READY":"READY TO RUN"}</span></div>
          <p>Evaluates actual Alice–Bob–Trent protocol decisions across all Pauli eigenstates, X/Y/Z bases, supported attack models and transfer stages. Attacks are injected at probability 100%; the honest baseline measures false rejection.</p>
          <button className="primary" disabled={!online||phase12Loading} onClick={()=>void runPhase12()}>{phase12Loading?"Evaluating protocol matrix…":"Run Phase 12 evaluation ↗"}</button>
          {phase12Result&&<><div className="metrics">
            <Metric label="HONEST FALSE REJECTION" value={pct(phase12Result.honest_baseline.false_rejection_rate)} note={phase12Result.honest_baseline.trials+" honest protocol runs"}/>
            <Metric label="ATTACK FALSE ACCEPTANCE" value={pct(phase12Result.attacked_population.false_acceptance_rate)} note={phase12Result.attacked_population.trials+" attack-injected runs"}/>
            <Metric label="HONEST 95% CI" value={phase12Result.honest_baseline.false_rejection_rate_wilson_95ci.map(pct).join(" – ")} note="Wilson interval"/>
            <Metric label="ATTACK 95% CI" value={phase12Result.attacked_population.false_acceptance_rate_wilson_95ci.map(pct).join(" – ")} note="Wilson interval"/>
          </div>
          <div className="analyst"><small>EMPIRICAL RESILIENCE RANKING · LOWEST FALSE-ACCEPTANCE FIRST</small>
            <div className="history">{phase12Result.ranking.slice(0,12).map((r,i)=><div className="history-row" key={r.attack+r.stage+i}><b>{r.attack.replace(/_/g," ")}</b><span>{r.stage.replace(/_/g," ")}</span><span>{r.false_acceptances}/{r.trials}</span><strong>{pct(r.false_acceptance_rate)}</strong></div>)}</div>
          </div>
          <div className="notice"><b>MODEL LIMITATIONS</b><span>{phase12Result.limitations.join(" ")}</span></div></>}
        </div>
      </section>

      <section id="phase13" className="section">
        <div className="section-head"><div><small>08 / PHASE 13 · OPERATING-POINT OPTIMIZATION</small><h2>Threshold optimizer</h2></div><label>FAR / FRR TRADE-OFF</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>MULTI-SEED SENSITIVITY ANALYSIS</small><h3>Find a defensible verification threshold</h3></div><span className="chip">{phase13Result?"SWEEP COMPLETE":"READY TO RUN"}</span></div>
          <p>Sweeps eight acceptance thresholds using the Phase 12 end-to-end verifier, three random seeds, three Pauli states, three measurement bases and three attack families. The same seeds are reused across thresholds for paired comparisons.</p>
          <button className="primary" disabled={!online||phase13Loading} onClick={()=>void runPhase13()}>{phase13Loading?"Running multi-seed threshold sweep…":"Optimize verification threshold ↗"}</button>
          {phase13Result&&<>
            <div className="metrics">
              <Metric label="BALANCED-ERROR THRESHOLD" value={phase13Result.recommended_threshold.threshold.toFixed(2)} note="Equal FAR / FRR weighting"/>
              <Metric label="RECOMMENDED FAR" value={pct(phase13Result.recommended_threshold.false_acceptance_rate)} note="Pooled attack acceptance"/>
              <Metric label="RECOMMENDED FRR" value={pct(phase13Result.recommended_threshold.false_rejection_rate)} note="Pooled honest rejection"/>
              <Metric label="PARETO CANDIDATES" value={String(phase13Result.pareto_thresholds.length)} note="Non-dominated operating points"/>
            </div>
            <div className="analyst"><small>THRESHOLD RESPONSE CURVE · FAR VS FRR</small>
              <div className="history">
                <div className="history-row history-head"><span>THRESHOLD</span><span>FALSE ACCEPT</span><span>FALSE REJECT</span><span>BALANCED</span></div>
                {phase13Result.threshold_results.map(r=><div className="history-row" key={r.threshold}><b>{r.threshold.toFixed(2)}{phase13Result.pareto_thresholds.includes(r.threshold)?" · PARETO":""}</b><span>{pct(r.false_acceptance_rate)}</span><span>{pct(r.false_rejection_rate)}</span><span>{pct(r.balanced_error_rate)}</span></div>)}
              </div>
            </div>
            <div className="notice"><b>FRR-CONSTRAINED OPTION</b><span>{phase13Result.constrained_recommendation?("Threshold "+phase13Result.constrained_recommendation.threshold.toFixed(2)+" meets the configured 5% FRR ceiling with FAR "+pct(phase13Result.constrained_recommendation.false_acceptance_rate)+"."):"No tested threshold met the configured 5% FRR ceiling."}</span></div>
            <div className="notice"><b>LIMITATIONS</b><span>{phase13Result.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="phase14" className="section">
        <div className="section-head"><div><small>09 / PHASE 14 · RED TEAM VS BLUE TEAM</small><h2>Adaptive defense lab</h2></div><label>TRAIN / HOLDOUT EVALUATION</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>BOUNDED POLICY LEARNING</small><h3>Compare static and attack-specific verification</h3></div><span className="chip">{phase14Result?"HOLDOUT COMPLETE":"READY TO RUN"}</span></div>
          <p>The red team selects from known attack families. The blue team learns one global threshold and one threshold per attack family using training seeds, then compares both policies on disjoint held-out seeds. False acceptance is weighted three times false rejection in the default utility score.</p>
          <button className="primary" disabled={!online||phase14Loading} onClick={()=>void runPhase14()}>{phase14Loading?"Training policies and evaluating holdout…":"Run red-team / blue-team evaluation ↗"}</button>
          {phase14Result&&<>
            <div className="metrics">
              <Metric label="STATIC HOLDOUT COST" value={phase14Result.holdout.static_policy.utility_cost.toFixed(3)} note={"Global threshold "+phase14Result.training.static_threshold.toFixed(2)}/>
              <Metric label="ADAPTIVE HOLDOUT COST" value={phase14Result.holdout.adaptive_policy.utility_cost.toFixed(3)} note="Attack-specific thresholds"/>
              <Metric label="UTILITY IMPROVEMENT" value={phase14Result.holdout.utility_improvement.toFixed(3)} note="Positive favors adaptive"/>
              <Metric label="ADAPTIVE HOLDOUT FAR" value={pct(phase14Result.holdout.adaptive_policy.false_acceptance_rate)} note="Attack acceptance fraction"/>
            </div>
            <div className="analyst"><small>HELD-OUT PERFORMANCE BY ATTACK FAMILY</small>
              <div className="history">
                <div className="history-row history-head"><span>ATTACK</span><span>ADAPTIVE τ</span><span>STATIC FAR</span><span>ADAPTIVE FAR</span></div>
                {phase14Result.holdout.by_attack.map(row=><div className="history-row" key={row.attack}><b>{row.attack.replace(/_/g," ")}</b><span>{row.threshold_selected.toFixed(2)}</span><span>{pct(row.static.false_acceptance_rate)}</span><span>{pct(row.adaptive.false_acceptance_rate)}</span></div>)}
              </div>
            </div>
            <div className="notice"><b>POLICY INTERPRETATION</b><span>Adaptive policy selects thresholds by known attack label. A positive utility improvement favors the adaptive policy under the configured cost ratio; negative means the static baseline performed better on these held-out runs.</span></div>
            <div className="notice"><b>LIMITATIONS</b><span>{phase14Result.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="phase15" className="section">
        <div className="section-head"><div><small>10 / PHASE 15 · THREAT INTELLIGENCE</small><h2>Unknown-attack detection</h2></div><label>HELD-OUT NOVELTY TEST</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>BEHAVIORAL CLASSIFICATION</small><h3>Classify known attacks and flag withheld families</h3></div><span className="chip">{phase15Result?"EVALUATION COMPLETE":"READY TO RUN"}</span></div>
          <p>Trains transparent nearest-centroid signatures on aggregate verifier outcomes and protocol context. Amplitude damping is withheld from training and evaluated only on separate seeds. The model receives no attack label as an input feature.</p>
          <button className="primary" disabled={!online||phase15Loading} onClick={()=>void runPhase15()}>{phase15Loading?"Training detector and testing withheld family…":"Run threat-intelligence evaluation ↗"}</button>
          {phase15Result&&<>
            <div className="metrics">
              <Metric label="KNOWN ATTACK ACCURACY" value={pct(phase15Result.known_attack_classification.accuracy)} note={phase15Result.known_attack_classification.samples+" held-out known observations"}/>
              <Metric label="KNOWN MACRO F1" value={phase15Result.known_attack_classification.macro_f1.toFixed(3)} note="Unweighted class average"/>
              <Metric label="UNKNOWN DETECTION RECALL" value={pct(phase15Result.unknown_attack_detection.unknown_detection_recall)} note={phase15Result.unknown_attack_detection.detected_unknowns+"/"+phase15Result.unknown_attack_detection.true_unknowns+" withheld observations flagged"}/>
              <Metric label="KNOWN FALSE-NOVELTY RATE" value={pct(phase15Result.unknown_attack_detection.known_false_novelty_rate)} note="Known observations incorrectly flagged"/>
            </div>
            <div className="analyst"><small>KNOWN-FAMILY CLASSIFICATION · PRECISION / RECALL / F1</small>
              <div className="history">
                <div className="history-row history-head"><span>ATTACK FAMILY</span><span>PRECISION</span><span>RECALL</span><span>F1</span></div>
                {phase15Result.known_attack_classification.per_class.map(row=><div className="history-row" key={row.label}><b>{row.label.replace(/_/g," ")}</b><span>{pct(row.precision)}</span><span>{pct(row.recall)}</span><span>{row.f1.toFixed(3)}</span></div>)}
              </div>
            </div>
            <div className="notice"><b>WITHHELD FAMILY</b><span>{phase15Result.unknown_attack_detection.unknown_family.replace(/_/g," ")} was excluded from centroid training and novelty-threshold calibration. The novelty threshold was {phase15Result.detector.novelty_threshold.toFixed(4)}.</span></div>
            <div className="notice"><b>LIMITATIONS</b><span>{phase15Result.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="phase16" className="section">
        <div className="section-head"><div><small>11 / PHASE 16 · INTELLIGENCE FUSION</small><h2>Confidence-aware defense fusion</h2></div><label>THREE-POLICY HELD-OUT COMPARISON</label></div>
        <div className="panel tool">
          <div className="panel-head"><div><small>THREAT INTELLIGENCE × ADAPTIVE DEFENSE</small><h3>Fuse classifier reliability with policy selection</h3></div><span className="chip">{phase16Result?"FUSION EVALUATED":"READY TO RUN"}</span></div>
          <p>Runs Phase 15 classification and Phase 14 policy learning with separate seed groups. Per-family held-out precision is treated as a class-level confidence proxy: high-confidence classes use their adaptive threshold; lower-confidence classes fall back to the global threshold. All policies are compared on the same policy holdout seeds.</p>
          <button className="primary" disabled={!online||phase16Loading} onClick={()=>void runPhase16()}>{phase16Loading?"Fusing intelligence and evaluating policies…":"Run intelligence-fusion evaluation ↗"}</button>
          {phase16Result&&<>
            <div className="metrics">
              <Metric label="STATIC UTILITY COST" value={phase16Result.policy_comparison.static.utility_cost.toFixed(3)} note={"FAR "+pct(phase16Result.policy_comparison.static.false_acceptance_rate)}/>
              <Metric label="ADAPTIVE UTILITY COST" value={phase16Result.policy_comparison.adaptive.utility_cost.toFixed(3)} note={"FAR "+pct(phase16Result.policy_comparison.adaptive.false_acceptance_rate)}/>
              <Metric label="INTELLIGENCE-GUIDED COST" value={phase16Result.policy_comparison.intelligence_guided.utility_cost.toFixed(3)} note={"FAR "+pct(phase16Result.policy_comparison.intelligence_guided.false_acceptance_rate)}/>
              <Metric label="UNKNOWN-FAMILY RECALL" value={pct(phase16Result.fusion.unknown_detection_recall)} note="Phase 15 withheld-family signal"/>
            </div>
            <div className="analyst"><small>PER-FAMILY CONFIDENCE GATE AND THRESHOLD</small>
              <div className="history">
                <div className="history-row history-head"><span>FAMILY</span><span>PRECISION</span><span>GATE</span><span>FUSED τ</span></div>
                {phase16Result.policy_comparison.by_family.map(row=><div className="history-row" key={row.attack_family}><b>{row.attack_family.replace(/_/g," ")}</b><span>{pct(row.classifier_precision_proxy)}</span><span>{row.confidence_gate_passed?"ADAPTIVE":"GLOBAL"}</span><span>{row.intelligence_guided_threshold.toFixed(2)}</span></div>)}
              </div>
            </div>
            <div className="notice"><b>UTILITY IMPROVEMENT</b><span>Intelligence-guided vs static: {phase16Result.policy_comparison.intelligence_vs_static_utility_improvement.toFixed(4)}. Intelligence-guided vs adaptive: {phase16Result.policy_comparison.intelligence_vs_adaptive_utility_improvement.toFixed(4)}. Positive values favor the intelligence-guided policy.</span></div>
            <div className="notice"><b>CONFIDENCE INTERPRETATION</b><span>{phase16Result.fusion.confidence_interpretation} {phase16Result.fusion.fallback}</span></div>
            <div className="notice"><b>LIMITATIONS</b><span>{phase16Result.limitations.join(" ")}</span></div>
          </>}
        </div>
      </section>

      <section id="security" className="section">
        <div className="section-head"><div><small>07 / STATISTICAL SECURITY</small><h2>False-acceptance analysis</h2></div><label>MODEL-DEPENDENT BOUND</label></div>
        <div className="tools-grid">
          <form className="panel tool" onSubmit={calcBound}><div className="panel-head"><div><small>BOUND CALCULATOR</small><h3>Configure parameters</h3></div><span className="glyph">ƒ</span></div><label>MAXIMUM ADVERSARIAL FIDELITY · FMAX</label><input type="number" min="0" max="1" step=".01" value={fmax} onChange={e=>setFmax(+e.target.value)}/><label>VERIFICATION REPETITIONS · λ</label><input type="number" min="1" max="100000" value={lambda} onChange={e=>setLambda(+e.target.value)}/><div className="formula">P(false accept) = P[X ≥ ceil(τλ)]<br/>X ~ Binomial(λ, (1 + Fmax) / 2)</div><button className="secondary" disabled={!online}>Calculate upper bound ↗</button></form>
          <div className="panel bound-result"><small>THRESHOLD-AWARE FALSE-ACCEPT PROBABILITY</small><strong>{bound===null?"—":bound.toExponential(4)}</strong><p>{bound===null?"Enter model parameters and calculate the theoretical upper bound under the stated assumptions.": "For Fmax = "+fmax+", λ = "+lambda+", and threshold = "+threshold+". Exact binomial tail under the ideal independent-test model."}</p><div className="notice"><b>CAUTION</b><span>This expression is not a universal security guarantee. Validity depends on the protocol and threat model.</span></div></div>
        </div>
      </section>

      <section className="section"><div className="section-head"><div><small>SESSION ACTIVITY</small><h2>Recent experiments</h2></div><label>THIS BROWSER SESSION</label></div>
        {history.length?<div className="history"><div className="history-row history-head"><span>ATTACK VECTOR</span><span>DETECTION</span><span>FALSE POSITIVE</span><span>TIME</span></div>{history.map(h=><div className="history-row" key={h.id}><b>{h.attack.replace(/_/g," ")}</b><span>{pct(h.detection)}</span><span>{pct(h.fp)}</span><span>{h.time}</span></div>)}</div>:<div className="history-empty">No experiments in this session yet. Your runs will appear here.</div>}
      </section>
      <footer><span>Q-SHIELD · QUANTUM SIGNATURE SECURITY ANALYSIS</span><span>RESEARCH PROTOTYPE · NOT FOR PRODUCTION CRYPTOGRAPHY</span></footer>
    </main>
  </div>;
}