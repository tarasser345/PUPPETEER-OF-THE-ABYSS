# Frozen pre-LDtk ASCII maps (uniqueness baseline)

These five files are the **last hand-authored ASCII layouts of Act I**, captured from git
`9fab083` (= `5417117^`, the parent of the "локации переведены на LDtk-карты" commit) before
`Assets/Game/Resources/Levels/*.txt` were replaced by the LDtk-generated exports.

The staging validator (`tools/validate_ldtk.py`, section "Uniqueness") compares the new LDtk
silhouettes against these originals. Comparing against the live `Assets/Game/Resources/Levels`
folder is no longer meaningful after the integration: those files now contain the LDtk exports
themselves, which made every "new vs old" similarity equal to 1.0.

The numbers reproduce the original staging report exactly (new map vs old Act I layout):

| level | similarity |
|---|---|
| tutorial | 0.7865 |
| foyer | 0.8433 |
| opera | 0.8328 |
| circus | 0.8533 |
| trial | 0.8730 |

Provenance (git blob + sha256 of the stored file):

| file | git blob @ 9fab083 | sha256 |
|---|---|---|
| tutorial.txt | b1dd6bdcab36a4c20df641391d1998b17f187111 | 21754645FFF1FB2F093A5648BD9473901A0996152B89B458D61841386B92E424 |
| foyer.txt | d3aa294105a63518b4edcc56701336507eb7eb19 | 18810762E5BC247DDC7CB9F06AEC559216500E252073643B1A6B07EAF099338B |
| opera.txt | 3c4536505a11fac6f6c70c7d8464a04a7d901152 | 1E1A53B0FEDC20EBE9E02CD4CF28394A0FC05F385EFC8A295A6B5744238EF2E8 |
| circus.txt | 091e0aded3e996b1a96d4e834631228372be3810 | BFB86FB7796CCC53E4ADD4BE965E5A51B98AEADCDE4A8B92EB807B5A45A94093 |
| trial.txt | 3ce5fe406566503a2c8e15cf844a4fc12723d0a4 | C2E026CB05D21F54929B51AFF6F02BC2A3ED6A1F63C5376948E77ADF4CF605B2 |

Restore with:

```powershell
git show 9fab083:Assets/Game/Resources/Levels/tutorial.txt > ref/old_ascii/tutorial.txt
```
