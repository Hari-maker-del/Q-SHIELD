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
type ProtocolResult = {
  status:string;accepted:boolean;attack:string;attack_stage:string;attack_applied:boolean;
  rejection_stage:string|null;trent_verification:{accepted:boolean;state_fidelity:number;equal_fraction:number;equal_count:number;repetitions:number}|null;
  bob_verification:{accepted:boolean;state_fidelity:number;equal_fraction:number;equal_count:number;repetitions:number}|null;
  teleportation_fidelities:number[];event_log:{step:number;actor:string;event:string}[];limitations:string[];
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
  const [history,setHistory]=useState<HistoryItem[]>([]),[error,setError]=useState("");
  const [circuitQubits,setCircuitQubits]=useState(2),[circuitOps,setCircuitOps]=useState<CircuitOp[]>([]);
  const [gateTarget,setGateTarget]=useState(0),[channelProbability,setChannelProbability]=useState(.15),[rotationAngle,setRotationAngle]=useState(1.5708);
  const [circuitResult,setCircuitResult]=useState<CircuitResult|null>(null),[circuitLoading,setCircuitLoading]=useState(false);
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
  async function calcBound(e:FormEvent) {
    e.preventDefault();setError("");
    try{const d=await request("/api/security/false-accept-probability",{f_max:fmax,repetitions:lambda,acceptance_threshold:threshold});setBound(d.false_accept_probability);}
    catch(err){setError(err instanceof Error?err.message:"API request failed");}
  }
  const nav=[["overview","Overview","01"],["attacks","Attack lab","02"],["quantum","Quantum tools","03"],["circuit","Circuit lab","04"],["protocol","Signature protocol","05"],["security","Security bounds","06"]];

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
            <div className="gate-palette">{["h","x","y","z","rx","ry","rz"].map(g=><button type="button" key={g} onClick={()=>addGate(g,[gateTarget])}>{g.toUpperCase()}</button>)}</div>\n            <div className="range-head"><label>ROTATION ANGLE · RX / RY / RZ</label><b>{rotationAngle.toFixed(2)} rad</b></div><input className="range" type="range" min="-6.2832" max="6.2832" step=".1" value={rotationAngle} onChange={e=>setRotationAngle(+e.target.value)}/>\n            <button type="button" className="measure-button" onClick={addMeasurement}>＋ Add measurement on q{gateTarget}</button>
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
\n      <section id="protocol" className="section">
        <div className="section-head"><div><small>04 / END-TO-END WORKFLOW</small><h2>Alice · Bob · Trent protocol</h2></div><label>ARBITRATED SIGNATURE DEMO</label></div>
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

      <section id="security" className="section">
        <div className="section-head"><div><small>06 / STATISTICAL SECURITY</small><h2>False-acceptance analysis</h2></div><label>MODEL-DEPENDENT BOUND</label></div>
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