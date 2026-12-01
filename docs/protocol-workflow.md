# Q-SHIELD single-qubit arbitrated signature workflow

## Scope

The protocol module is an educational, idealized, one-qubit workflow inspired by arbitrated quantum-signature designs. It is not a faithful reproduction of every step or resource allocation in a published multi-qubit protocol. It is not a production signature system or a security proof.

The simulation assumes a known classical description of the message state so Alice can prepare independent copies. It does not clone an arbitrary unknown quantum state.

## Actors and message flow

1. **Alice:** prepares independent copies of the selected known state. She teleports one copy to Bob and prepares a separate reference for Trent.
2. **Alice to Trent:** encrypts the reference state with the prototype enhanced QOTP transform. The demo key is generated locally from the experiment seed; no real key distribution is implemented.
3. **Bob:** teleports the received state to Trent.
4. **Trent:** decrypts the reference and compares the relayed state against it using repeated ideal swap-test outcome sampling. A failed comparison rejects the run.
5. **Trent to Bob:** if Trent's check passes, Trent teleports the checked state back to Bob.
6. **Bob:** compares the returned state against his independently prepared reference. Both Trent and Bob must accept for the run to be labelled accepted.

## Attack injection

The simulator can inject bit flip, phase flip, depolarizing, amplitude damping, intercept/resend, and random-state forgery at one of three transfer boundaries: alice_to_bob, bob_to_trent, and trent_to_bob.

Replay and impersonation are separate abstract authentication-guard demonstrations. They immediately reject an attack-marked attempt. They do not implement nonces, certificates, identity proof, a replay cache, or authenticated classical channels.

## API

- GET /api/protocol/attacks — protocol attack names and injection stages.
- POST /api/protocol/run — execute a protocol run.

Example request:

    {
      "state": "Y+",
      "seed": 42,
      "attack": "bit_flip",
      "attack_stage": "alice_to_bob",
      "attack_probability": 1.0,
      "measurement_basis": "Z",
      "verification_repetitions": 128,
      "acceptance_threshold": 0.9
    }

## Interpretation

The reported accepted field means only that both idealized statistical comparisons passed for this simulated run. It does not establish unforgeability, non-repudiation, identity authentication, or unconditional security. The swap-test probabilities are sampled from the pure-state fidelity formula; a full physical circuit, noise model, adversarial strategy space, and formal proof are future work.
