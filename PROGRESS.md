# Terraform 004 Progress

## 22 Nov 2026
**Topics covered:** module folder structure, files created by each command, `.terraform.lock.hcl`, where to run `init`, local vs remote backend, drift.

**Lab:** `Terraform-module-revision` (`dev/` = root, `modules/ec2` = child). Structure fixed by Madan, `terraform validate` passed. Nothing applied.

### Question bank results
| Question | My answer | Correct | Result |
|---|---|---|---|
| A1 | A | B | Wrong |
| A2 | A | B | Wrong |
| A3 | A | B | Wrong |
| A4 | A | C | Wrong (mixed up best practice with required) |
| A5 | C | C | Right |

**Section A score: 1/5**

| Question | My answer | Correct | Result |
|---|---|---|---|
| B1 | B | B | Right |
| B2 | B | B | Right |
| B3 | C | C | Right (key reason: `source` must be a literal string) |
| B4 | B | B | Right |
| B5 | B | B | Right |
| B6 | C | C | Right |
| B7 | D | D | Right |

**Section B score: 7/7**

| Question | My answer | Correct | Result |
|---|---|---|---|
| C1 | B | B | Right |
| C2 | B | B | Right |
| C3 | B | B | Right |
| C4 | A | A | Right |
| C5 | A | C | Wrong |
| C6 | B | B | Right |
| C7 | A | B | Wrong |

**Section C score: 5/7**

| Question | My answer | Correct | Result |
|---|---|---|---|
| D1 | B | B | Right (root can pass values, but only through the module block) |
| D2 | A | B | Wrong |
| D3 | C | B | Wrong |
| D4 | B | B | Right |
| D5 | D | B | Wrong |
| D6 | B,D | B,D | Right |
| D7 | D | D | Right |
| D8 | A,B | A,B,C,D | Wrong |

**Section D score: 4/8**

| Question | My answer | Correct | Result |
|---|---|---|---|
| E1 | B | B | Right |
| E2 | A | B | Wrong |
| E3 | A | B | Wrong |
| E4 | A | B | Wrong |
| E5 | C | C | Right |
| E6 | A | B | Wrong |
| F1 | C | C | Right |
| F2 | C | B | Wrong |
| F3 | A | B | Wrong |
| F4 | B | B | Right |
| G1 | A | A | Right |
| G2 | B | B | Right |
| G3 | A | B | Wrong |
| G4 | A | B | Wrong |
| G5 | D | B | Wrong |
| H1 | B | B | Right |
| H2 | B | B | Right |
| H3 | A | A | Right |
| H4 | A | A,B | Wrong (one of two) |
| H5 | D | A | Wrong |
| H6 | B | B | Right |
| I1 | B | B | Right |
| I2 | D | B | Wrong |
| I3 | B | B | Right |
| I4 | B | B | Right |
| I5 | A,B | A,B | Right |
| I6 | B | B | Right |
| J1 | AMI hardcoded, instance type variable | Security settings hardcoded, AMI and type variable | Wrong |
| J2 | Value not declared | Missing output, or count/for_each index needed | Partial (no mark) |
| J3 | NA | Lock file is providers only; pin version or ref | Wrong |
| J4 | NA | Default and aliased provider, `providers` map | Wrong |
| J5 | NA | Caller loses control; blocks meta-arguments and safe removal | Wrong |

**First-attempt scores:** A 1/5, B 7/7, C 5/7, D 4/8, E 2/6, F 2/4, G 2/5, H 4/6, I 5/6, J 0/5. **Total 32/59 (54%).**

**Retake of earlier misses: 8/9.** A1, A3, A4, C5, C7, D2, D3 and D5 right. A2 wrong again (answered C, correct B).

### Mistake log
- A1: The root module is the folder where I run the command, even if it is normally called as a child.
- A2: Every Terraform run has exactly one root module. Each module block adds a child, not a root.
- A3: Calling another module does not make a module root. Any called module is a child, and it can also be a parent.
- A4: A module needs only one `.tf` file. `main.tf`, `variables.tf` and `outputs.tf` are naming conventions, and Terraform reads all `.tf` files in a folder together.
- C5: `.terraform.lock.hcl` locks providers only. Pin modules with an exact `version` (registry) or `?ref=` (Git).
- C7: Child modules declare a minimum provider version (`>=`). The root sets the tighter limit (`~>`).
- D2: Only root variables can prompt. A required child variable that is not passed gives "Missing required argument".
- D3: Passing an argument the child did not declare gives "Unsupported argument". Locals come only from a `locals` block.
- D5: Same variable name in root and child means no connection. If the module block does not pass it, the child uses its own default.
- A2 (missed twice): One run has one root, regardless of providers, module blocks or workspaces.
- D8: A module argument can be a literal, `var`, `local`, or another module's output.
- E2: Child outputs show on the CLI only if the root re-exports them.
- E3: With count, the index goes after the module name: `module.web[0].ip`.
- E4: With for_each, the key goes after the module name: `module.web["prod"].ip`.
- E6: Referencing another module's output creates an implicit dependency, so `depends_on` is not needed.
- F2: A for_each resource address is `module.web["a"].aws_instance.this`.
- F3: Every nesting level repeats `module.`: `module.app.module.db.aws_db_instance.this`.
- G3: A child accepts an aliased provider with `configuration_aliases` inside `required_providers`.
- G4: A module with its own provider block cannot use count, for_each or depends_on.
- G5: `providers` is a map because one module can use several providers.
- H4: Both a `moved` block and `terraform state mv` prevent recreation after a refactor.
- H5: `moved` uses `from` and `to` with unquoted full addresses.
- I2: Registry tags need full semver, such as `v1.0.4` or `1.0.4`. `1.0` is not valid.
- J1: Hardcode what teams must not change (security). Make what teams choose a variable.
- J2: "Unsupported attribute" means no such output, or a missing `[0]` / `["key"]` on count/for_each.
- J3: The lock file never pins modules. Use an exact `version` or `?ref=`.
- J4: Multi-region needs an aliased provider passed with `providers = { aws = aws.alias }`.
- J5: Reusable modules should not contain provider blocks, so callers control region and credentials and meta-arguments keep working.

### What to do next
- Revise the weak areas first: module addressing with count/for_each (E3, E4, F2, F3), providers in modules (G3, G4, G5, J4, J5), `moved` (H4, H5).
- Retake the 19 still wrong: A2, D8, E2, E3, E4, E6, F2, F3, G3, G4, G5, H4, H5, I2, J1, J2, J3, J4, J5.
- Still pending: 5 practice questions on my EC2 module, the drift check question, and the 8 `local_file` lab predictions.
