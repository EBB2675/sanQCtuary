# Restricted CI Reference Generator : config wizard


This module generates **explicit CI reference configuration lists** (`refs { ... }`), based on user-defined constraints on orbital groups, total electron count, and target spin multiplicity.

The output is intended to be inserted directly into an ORCA input file.

---

## Scope and Non-Goals

### In scope
- Generate occupation masks `{n0 n1 n2 ...}` with `ni ∈ {0,1,2}`
- Enforce total active electron count (`nel`)
- Enforce active orbital count (`norb`)
- Enforce spin multiplicity constraints
- Support user-defined **hole** and **particle** constraints on orbital subsets
- Produce ORCA-compatible `%casscf refs` blocks

### Explicitly out of scope
- CSF generation
- Spin-coupling or determinant-level control
- Symmetry handling beyond spin multiplicity
- RASSCF / GASSCF semantics beyond what can be expressed as explicit CFG lists

---

## Definitions

### Active orbitals
- Indexed `0 .. norb-1`
- Each orbital occupancy `ni ∈ {0,1,2}`

### Configuration (CFG)
- An occupation vector of length `norb`:
  ```
  {n0 n1 n2 ... n_(norb-1)}
  ```
- Must satisfy:
  ```
  sum(ni) = nel
  ```

---

## Spin Multiplicity Constraint

Let:
- `mult` be the target spin multiplicity
- `S = (mult - 1) / 2`
- `n1 = number of orbitals with ni == 1`

A configuration is **spin-allowed** if:
```
n1 ≥ 2S
(n1 - 2S) is even
```

Configurations violating this condition are rejected.

---

## Hole Constraints

A **hole** is defined relative to **double occupation (2 electrons per orbital)**.

For a set of orbitals `A`:

```
holes(A) = 2 * |A| - sum(ni for i in A)
```

### Supported modes
- **maximum holes**
  ```
  holes(A) ≤ N
  ```
- **exact holes**
  ```
  holes(A) == N
  ```

Examples:
- `ni = 2` → 0 holes
- `ni = 1` → 1 hole
- `ni = 0` → 2 holes

---

## Particle Constraints

A **particle** is defined relative to **empty orbitals (0 electrons)**.

For a set of orbitals `B`:

```
particles(B) = sum(ni for i in B)
```

### Supported modes
- **maximum particles**
  ```
  particles(B) ≤ N
  ```
- **exact particles**
  ```
  particles(B) == N
  ```

Examples:
- `ni = 0` → 0 particles
- `ni = 1` → 1 particle
- `ni = 2` → 2 particles

---

## Full CI Orbital Groups

Orbital groups declared as **full CI** have **no local occupancy constraints**.

They are only constrained by:
- total electron count
- spin multiplicity
- other group constraints

---

## User Constraint Model

Users specify:
- `nel`: total number of active electrons
- `norb`: number of active orbitals
- `mult`: target spin multiplicity
- one or more orbital group constraints of the following types:
  - hole constraint
  - particle constraint
  - full CI (no constraint)

Orbital groups MAY overlap only if constraints are compatible.  
Conflicting constraints obviously raises an error :smile:

---

## Enumeration Rules

The tool MUST:

1. Enumerate all occupation vectors `{ni}` with:
   ```
   ni ∈ {0,1,2}
   sum(ni) = nel
   ```
2. Apply all hole and particle constraints
3. Apply spin multiplicity filter
4. Output all remaining configurations

Enumeration uses pruning to avoid combinatorial explosion.

---

## Output Format

The output must be compatible with ORCA `%casscf`:

```text
%casscf
  refs
    {2 2 2 0 0 0}
    {2 2 1 1 0 0}
    ...
  end

  nel <nel>
  norb <norb>
  mult <mult>
end
```

- One configuration per line
- Order is deterministic
- No additional annotations or comments inside the `refs` block

---

## Validation Rules

The tool raises an error if:
- Any configuration violates `nel` or `norb`
- No configuration survives all constraints
- Spin multiplicity is incompatible with all generated configurations
- Orbital indices are out of range
- Constraint definitions are contradictory

---

## Intended Use Case

This tool is intended for:
- Restricted CI reference spaces 
- Model Hamiltonian studies
- Controlled multireference diagnostics
- Educational and benchmarking purposes

