# avas_example.py
from ase import Atoms

from sanqctuary.scf import PySCFRunner
from sanqctuary.selection import AVAS

# 1. Create a simple molecule
atoms = Atoms("H2O", positions=[(0, 0, 0), (0.757, 0.586, 0), (-0.757, 0.586, 0)])

# 2. Instantiate the PySCFRunner
scf_runner = PySCFRunner(basis="sto-3g")

# 3. Instantiate the AVAS selector
# We are interested in the 2p orbitals of the oxygen atom.
avas_selector = AVAS(embedder=scf_runner, ao_labels=["O 2p"])

# 4. Run the selector
results = avas_selector.run(atoms)

# 5. Print the results
print("Number of active orbitals:", results["n_cas"])
print("Active space orbitals (indices):", results["active_space_orbitals"])

