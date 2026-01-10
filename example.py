# example.py
from ase import Atoms

from sanqctuary.analytics import OrbitalEntropy
from sanqctuary.scf import PySCFRunner

# 1. Create a simple molecule
atoms = Atoms("H2O", positions=[(0, 0, 0), (0.757, 0.586, 0), (-0.757, 0.586, 0)])

# 2. Instantiate the PySCFRunner
scf_runner = PySCFRunner(basis="sto-3g")

# 3. Instantiate the OrbitalEntropy diagnostic
orbital_entropy_diagnostic = OrbitalEntropy(embedder=scf_runner)

# 4. Run the diagnostic
results = orbital_entropy_diagnostic.run(atoms)

# 5. Print the results
print("Orbital Entropies (s):")
print(results["s"])
