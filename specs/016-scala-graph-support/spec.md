# Feature Specification: Scala Graph Support

**Feature Branch**: `016-scala-graph-support`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "add Scala support to this project. I want to be able to process Scala graphs and convert them into graphs usable by Lursa AI."

## Clarifications

### Session 2026-12-07

- Q: How should a reader tell a Scala class, case class, trait, object, and enum apart? → A: Keep today's entity kinds (class, function, method). Add a visible form label (`class`, `case class`, `trait`, `object`, `enum`) on type entities. Constructors stay methods.
- Q: How should multiple Scala parameter lists appear on a callable? → A: Keep one flat parameter array. Add a 1-based list number on each parameter so the groups stay recoverable.
- Q: Which Scala bindings become graph entities? → A: Types, functions, methods, and constructors only. Named values, variables, and type aliases are not entities.
- Q: When a Scala file contains a syntax form this feature does not understand, what happens to the rest of that file? → A: Keep the understood types and callables in that file. The unrecognized construct adds no entity. The index continues.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Index a Scala Project into a Lursa-Ready Graph (Priority: P1)

A developer or agent operator points the indexer at a local Scala project (or a Scala package inside a larger tree). The resulting project graph is the same portable graph already handed to Lursa AI for other languages. It includes the Scala files that were discovered and the named code entities in them. Types use the existing class kind and carry a form label of `class`, `case class`, `trait`, `object`, or `enum`. Functions use the function kind. Methods and constructors use the method kind. Each entity records its name, the file it comes from, and a location that includes the starting line. A class and its companion object stay distinct even when they share a name: one form label is `class`, the other is `object`. No second conversion step is required before Lursa can load the graph.

**Why this priority**: Lursa can already consume project graphs. Scala projects produce nothing useful today because Scala source is not read as code. Entity extraction is the increment that makes a Scala project citable.

**Independent Test**: Index a small Scala fixture that defines one class, one case class, one trait, one object, one enum, one top-level function, one method, and one constructor. Confirm each planted name appears once, with the correct file and starting line. Confirm each type's form label, that the function kind is function, that the method and constructor kinds are method, and that a companion object is not collapsed into its class.

**Acceptance Scenarios**:

1. **Given** a project whose Scala sources define a class, a case class, a trait, an object, an enum, a top-level function, and a method, **When** the user indexes the project, **Then** the graph contains a distinct entity for each planted name, each tied to its source file and starting line.
2. **Given** a class and a companion object that share a simple name, **When** indexing completes, **Then** the graph contains two class-kind entities, one with form label `class` and one with form label `object`.
3. **Given** a case class or enum case with a parameter list, **When** indexing completes, **Then** the type is a class-kind entity with form label `case class` or `enum`, and the constructor is a separate method-kind entity.
4. **Given** a Scala file that also declares a named value, a variable, and a type alias, **When** indexing completes, **Then** those three names are not entities, and the types, functions, methods, and constructors in that file still are.
5. **Given** an otherwise identical project indexed before Scala support, **When** the user indexes a project that contains no Scala files, **Then** the graph still contains the same non-Scala entities it would have contained before this feature.
6. **Given** a successful index of a Scala project, **When** the graph is offered to Lursa the same way a Python or Dart graph is offered, **Then** Lursa can load it without a Scala-specific conversion step.

---

### User Story 2 - Follow Scala Imports, Calls, and Type Parents (Priority: P1)

An agent tracing a Scala codebase can follow relationships that are written in source: which file imports which in-project target, which function or method calls which in-project callable, and which type extends or mixes in which in-project parent. Every such relationship is labeled as taken directly from source.

**Why this priority**: A bag of names is not enough for Lursa to answer how Scala code fits together. Import, call, and parent links are the relationships agents already use on other languages.

**Independent Test**: Index a two-file fixture with one in-project import, one in-project call, and one type that extends or mixes in another type defined in the project. Confirm those three links exist and each is marked as extracted from source.

**Acceptance Scenarios**:

1. **Given** a Scala file that imports a type or member defined elsewhere in the indexed project, **When** indexing completes, **Then** the graph includes an import link from the importing file to that target, marked as extracted from source.
2. **Given** a function or method that calls another function or method defined in the indexed project, **When** indexing completes, **Then** the graph includes a call link from caller to callee, marked as extracted from source.
3. **Given** a class, case class, trait, object, or enum that extends or mixes in a type defined in the indexed project, **When** indexing completes, **Then** the graph includes a link from the child type to that parent, marked as extracted from source.
4. **Given** an import, call, or parent that refers only to something outside the indexed project, **When** indexing completes, **Then** the graph does not invent a link to a symbol that was not indexed.
5. **Given** a type-parent link extracted from Scala source, **When** a reader inspects it, **Then** it is not stored as the product's existing inferred "implements" relationship.

---

### User Story 3 - Cite Scala Callables with Signatures and Short Excerpts (Priority: P1)

An agent that has found a Scala function, method, or constructor can read how to call it from the graph. Parameters stay in one flat array, in source order. Each parameter shows its name, its declared type when the source writes one, whether the caller must supply it, whether it is an ordinary parameter, a repeated parameter, or an implicit or `using` parameter, and a 1-based list number for the parameter list it came from. The declared return type is present when the source writes one. Function, method, constructor, and type entities also carry a short verbatim excerpt of their source, under the same size limits and secret-file rules already used for other languages.

**Why this priority**: Lursa can locate a function by name and line, then still has to guess arguments. Scala makes that worse when a method has more than one parameter list or an implicit or `using` clause. Signatures and excerpts are what make the graph usable for citation.

**Independent Test**: Index a fixture method with two parameter lists, one default argument, one repeated parameter, and one implicit or `using` list, plus a short method and a method longer than the excerpt limit. Confirm one flat parameter array, the 1-based list number on each parameter, the types and roles, and that the excerpt follows the existing length and truncation rules.

**Acceptance Scenarios**:

1. **Given** a method with two parameter lists, **When** the project is indexed, **Then** the method has one flat parameter array in source order, and each parameter's 1-based list number shows which source list it came from.
2. **Given** a parameter with a declared type and a parameter with a default value, **When** indexing completes, **Then** the declared type is the source type text and the parameter with a default is not marked required.
3. **Given** a repeated (`*`) parameter and an implicit or `using` parameter list, **When** indexing completes, **Then** the repeated parameter is distinguishable from an ordinary parameter, and each implicit or `using` parameter is distinguishable from an ordinary caller-supplied parameter.
4. **Given** a function or method with a declared return type, **When** indexing completes, **Then** the node includes that return type as source text. **Given** a callable with no declared return type, **When** indexing completes, **Then** the node does not invent one.
5. **Given** a function, method, constructor, class, trait, object, or enum whose source is within the default excerpt limits, **When** indexing completes, **Then** the entity's excerpt is the verbatim declaration-through-body text and is marked as not truncated.
6. **Given** an entity whose source exceeds 40 lines or 2KB, **When** indexing completes, **Then** the excerpt stops at the first limit reached and is marked truncated.
7. **Given** snippet capture is turned off, or a tighter cap is set, **When** indexing completes, **Then** Scala entities follow that setting, and function, method, and constructor signatures remain present when excerpts are off.
8. **Given** a Scala file whose path matches the existing secret-file rule, **When** indexing completes, **Then** its entities do not receive a source excerpt.

---

### User Story 4 - Choose Scala among the Other Languages (Priority: P2)

An operator can index only Scala, or leave the default set, which now includes Scala together with every language the product already supports. Files that are not Scala still follow the existing discovery rules. A language name the product does not support is still rejected.

**Why this priority**: Mixed repositories are common. Operators already restrict languages per run; Scala has to participate in that control rather than always being on or always being off.

**Independent Test**: Index the same mixed Java-and-Scala fixture twice: once with only Scala enabled, and once with the default language set. Compare which files gain code entities.

**Acceptance Scenarios**:

1. **Given** no language selection is supplied, **When** the user indexes a project, **Then** Scala is included along with every language that was already enabled by default.
2. **Given** the user enables only Scala for a run, **When** indexing completes, **Then** only Scala sources gain Scala code entities, and files of other languages remain ordinary file entries when discovery includes them.
3. **Given** a project that contains both Java and Scala sources and both languages are enabled, **When** indexing completes, **Then** each language contributes its own code entities.
4. **Given** an unknown language name in the language selection, **When** the user runs index, **Then** the tool fails with a clear validation error naming the invalid language and does not write a success graph for that run.

---

### User Story 5 - Keep a Usable Graph When Scala Sources Are Messy (Priority: P2)

A developer indexes a real Scala tree: Scala 2 and Scala 3 sources side by side, a file with a syntax error, a file that mixes understood definitions with one unrecognized construct, worksheet-style Scala, and paths ignored by the project's ignore rules. Indexing finishes. Understood types and callables are kept, including the ones in a partly understood file. An unrecognized construct adds no entity. A file that cannot be parsed at all adds no code entities. Neither case aborts the run. Ignored files contribute nothing.

**Why this priority**: Scala codebases mix language generations and generated or broken files. An all-or-nothing parse would make the Lursa graph unusable on the first real repository.

**Independent Test**: Index a fixture that mixes a valid brace-syntax file, a valid indentation-syntax Scala 3 file, one `.scala` file that cannot be parsed, one Scala file with an understood method plus one unrecognized construct, one `.sc` worksheet with a named function or type, and one ignored Scala file. Confirm the run succeeds, the understood method in the mixed file is present, the unrecognized construct adds no entity, and the unreadable file adds no code entities.

**Acceptance Scenarios**:

1. **Given** one valid Scala 2-style file and one valid Scala 3 file that uses significant indentation, **When** indexing runs, **Then** the types, functions, methods, and constructors from both files appear in the graph.
2. **Given** a `.scala` file that cannot be parsed, **When** indexing runs, **Then** the overall index succeeds, that file remains a file entry when discovery includes it, and no code entities or links are added for that file.
3. **Given** a Scala file with one understood method and one construct this feature does not understand, **When** indexing runs, **Then** the understood method is present, the unrecognized construct adds no entity, and the index succeeds.
4. **Given** a `.sc` file with a named function or type, **When** indexing runs with Scala enabled, **Then** that function or type is extracted the same way as the same construct in a `.scala` file.
5. **Given** ignore rules that exclude a Scala path, **When** the user indexes the project, **Then** that path does not contribute Scala entities or Scala links.
6. **Given** at least one Scala file was skipped or only partly read, **When** indexing finishes, **Then** the user can tell from progress, logs, or the run summary that structure extraction was incomplete for some files.

---

### Edge Cases

- A project with no Scala files indexes successfully and gains no Scala entities.
- A Scala file that cannot be parsed at all contributes no code entities and does not abort the index.
- A Scala file that mixes understood definitions with one unrecognized construct keeps those understood types, functions, methods, and constructors. The unrecognized construct does not become an entity and does not abort the index.
- An empty or whitespace-only `.scala` file produces no code entities; the file entry remains when discovery includes it.
- The same simple name in two files stays two entities. Links attach to the entity that source actually names when that target is unambiguous inside the project.
- Nested types, functions, methods, and constructors are extracted. Nested values, variables, and type aliases are not entities.
- A named value, variable, type alias, or given value is not an entity. A given that is a method is extracted as a method. Anonymous functions, anonymous givens, and other unnamed constructs are omitted.
- Extension methods are extracted as methods, and the receiver written in source remains visible in the signature text.
- Symbolic method names are preserved as written.
- Package clauses and nested types do not merge distinct entities.
- Import, call, and parent targets that are ambiguous or external are omitted rather than guessed. Implicit arguments that the source does not write are not invented as calls.
- A by-name parameter keeps the by-name marker inside its declared type text.
- Type parameters appear in the signature text and are not turned into value parameters.
- Enum cases are findable: a simple case by name, and a parameter-bearing case as a constructor.
- `.sbt` build definitions are not treated as Scala source for this feature.
- Generated or vendored Scala that is not ignored is indexed like any other Scala file until the user excludes the path or turns Scala off.
- Re-indexing overwrites an existing graph file with the same overwrite behavior as the current index command.
- Very large Scala files still follow the existing file-size skip rule. One skipped file does not abort the index.
- Secret-pattern files still receive signatures and do not receive excerpts.
- Graphs produced before this feature remain valid when signatures or Scala entities are absent.

## Requirements *(mandatory)*

<!--
  Grapheinstein constitution constraints in scope for this feature:
  - Local-first / offline-capable defaults; no required cloud APIs or Scala compiler
  - CLI index enrichment; the same portable graph Lursa already loads
  - Typed edges with provenance extracted for source relationships
  - Modality: Scala source code. Docs, PDF, image, and media are unchanged
-->

### Functional Requirements

- **FR-001**: Indexing MUST treat Scala as a supported language and MUST extract code structure from enabled Scala sources in addition to the current file inventory and the languages already supported.
- **FR-002**: With Scala enabled, `.scala` and `.sc` files MUST be read as Scala. `.sbt` files MUST NOT be read as Scala for this feature.
- **FR-003**: For each successfully read Scala file, the system MUST extract named classes, case classes, traits, objects, enums, top-level functions, methods, and constructors when those constructs appear. Types MUST use the existing class kind. Functions MUST use the function kind. Methods and constructors MUST use the method kind. Named values, variables, and type aliases MUST NOT become entities.
- **FR-004**: Each type entity MUST carry a form label of exactly `class`, `case class`, `trait`, `object`, or `enum`, so a reader can tell those forms apart. A class and a companion object that share a name MUST remain distinct class-kind entities with form labels `class` and `object`. No new entity kind is introduced for a Scala type form.
- **FR-005**: Each extracted Scala entity MUST include a stable identity, a name, a kind (`class`, `function`, or `method`), the source file, and a location that includes at least the starting line. Type entities MUST also include the form label.
- **FR-006**: The graph MUST include an extracted definition link from the owning file or owning type to each extracted entity.
- **FR-007**: The graph MUST include an extracted import link when a Scala import refers to a target defined in the indexed project.
- **FR-008**: The graph MUST include an extracted call link when a Scala function, method, or constructor calls a callable defined in the indexed project.
- **FR-009**: The graph MUST include an extracted parent link when a Scala type extends or mixes in a type defined in the indexed project. That link MUST NOT use the existing inferred-only implements relationship.
- **FR-010**: Unresolved, ambiguous, or external import, call, and parent targets MUST NOT produce links to entities that were not indexed. The system MUST NOT invent calls for implicit arguments that are not written in source.
- **FR-011**: Every link created by Scala structure extraction MUST be marked as extracted from source.
- **FR-012**: Each Scala function, method, and constructor MUST carry one flat parameter array in source order. Each parameter MUST include its name, its declared type when the source writes one, whether it is required, a role of ordinary (`positional`), repeated (`rest`), or implicit or `using` (`implicit`), and a 1-based list number for the source parameter list it belongs to. The array MUST NOT be replaced by nested parameter-list groups.
- **FR-013**: A parameter with a default value MUST NOT be marked required. A repeated parameter MUST be role `rest`. A parameter in an implicit or `using` list MUST be role `implicit`. Declared types MUST be source text with line breaks and repeated spaces collapsed, including by-name markers. A return type MUST be included only when the source declares one.
- **FR-014**: Type parameters MUST appear in the signature text and MUST NOT be recorded as value parameters. Class, trait, object, and enum entities MUST carry the declaration as their signature and MUST NOT gain a value-parameter list; constructor parameters live on the constructor.
- **FR-015**: Function, method, constructor, class, case class, trait, object, and enum entities MUST carry a short source excerpt under the same default limits already used for other languages: 40 lines and 2KB, whichever is reached first, with truncation marked. Turning excerpts off or setting a tighter cap MUST apply to Scala. Secret-pattern files MUST NOT receive excerpts.
- **FR-016**: When no language selection is provided, Scala MUST be enabled together with every language already enabled by default. A one-run or saved language selection MUST be able to include or exclude Scala. An unknown language name MUST fail the run with a clear error and MUST NOT write a success graph.
- **FR-017**: Indexing MUST continue when an individual Scala file fails to parse. The run MUST still produce a valid graph when the project root is readable and the output path is writable. The user MUST be able to tell that some files were not fully structure-extracted.
- **FR-018**: Valid brace-syntax Scala and valid significant-indentation Scala 3 MUST both contribute their types, functions, methods, and constructors. When a file contains a syntax form this feature does not understand, the system MUST keep the types, functions, methods, and constructors it understood in that file, MUST NOT add an entity for the unrecognized construct, and MUST NOT abort the index. A file that cannot be parsed at all MUST contribute no code entities and MUST NOT abort the index.
- **FR-019**: Ignore rules and the existing maximum file size MUST keep applying. Ignored or skipped Scala paths MUST NOT contribute Scala entities or Scala links.
- **FR-020**: Scala indexing MUST run locally and offline. It MUST NOT require a network service or a Scala compiler.
- **FR-021**: Existing explain, path, query, and summary behaviors MUST work on a graph that contains Scala entities, so a user can ask about a Scala name and receive that entity without a separate conversion.
- **FR-022**: Graphs written before this feature MUST remain valid. Projects with no Scala files MUST NOT lose entities they already produced. New signature fields stay optional.

### Key Entities

- **Scala Type Entity**: A class-kind entity for a named class, case class, trait, object, or enum. The form label is exactly `class`, `case class`, `trait`, `object`, or `enum`. Identity includes name, file, and starting line. A companion object is a separate class-kind entity with form label `object`.
- **Scala Callable Entity**: A function-kind or method-kind entity. Constructors, including a case-class or enum-case constructor, and named extension methods use the method kind. It carries one flat parameter array and, unless excerpts are disabled, a short source excerpt.
- **Parameter**: One entry in that flat array, in source order. It records name, declared type when present, required or not, role `positional`, `rest`, or `implicit`, and a 1-based list number for its source parameter list.
- **Import Link**: An extracted link from a Scala file to an in-project import target.
- **Call Link**: An extracted link from a Scala callable to an in-project callee that the source actually names.
- **Parent Link**: An extracted link from a Scala type to an in-project type it extends or mixes in. Distinct from the inferred implements relationship.
- **Project Graph**: The same portable graph file Lursa AI already loads. Scala support adds entities and links to that graph; it does not introduce a second graph format.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a fixture that plants one class, one case class, one trait, one object, one enum, one top-level function, one method, and one constructor, indexing recovers 100% of those names with the correct starting line. Each type's form label matches its form. The function's kind is function. The method and constructor kinds are method.
- **SC-002**: On a fixture with one in-project import, one in-project call, and one in-project parent type, indexing recovers all three links, and 100% of them are marked as extracted from source.
- **SC-003**: On a method fixture with two parameter lists, one defaulted parameter, one repeated parameter, one implicit or `using` parameter, and one declared return type, a reader can recover every parameter's list number, name, declared type, required flag, and role from one flat array, plus the return type, with no invented type. Parameters from the first source list are numbered 1, and parameters from the second are numbered 2.
- **SC-004**: Excerpt behavior matches the existing rules on a short entity and on an entity over 40 lines or 2KB: within both limits, truncation marked only when cut, no excerpt when capture is off, and no excerpt on a secret-pattern path. Signatures remain when excerpts are off.
- **SC-005**: A mixed fixture with one unreadable `.scala` file, one file that contains an understood method plus one unrecognized construct, one valid brace-syntax file, and one valid indentation-syntax Scala 3 file completes indexing successfully. Both fully valid files contribute their planted names. The mixed file contributes the understood method and no entity for the unrecognized construct. The unreadable file contributes no code entities and does not abort the run.
- **SC-006**: Restricting a mixed Java-and-Scala fixture to Scala yields Scala code entities only. The default language set yields code entities for both languages. An unknown language name ends the run with an error and no success graph.
- **SC-007**: After indexing, asking the existing explain or query flow for a planted Scala method name returns that method. The graph file is acceptable to the same Lursa load path used for other project graphs, with no Scala-only conversion.
- **SC-008**: A developer can index a sample of at least 200 non-ignored Scala files and receive a graph in under 3 minutes on a typical developer laptop, excluding install time, entirely offline.
- **SC-009**: Re-indexing a non-Scala fixture that previously indexed cleanly still produces the same code-entity names as before this feature.

## Assumptions

- "Add Scala support" means reading Scala source into the project graph this product already writes. "Graphs usable by Lursa AI" means that graph file, loaded the same way Lursa loads graphs from Python, Dart, and the other supported languages. A separate converter for some other Scala graph format is out of scope.
- Scala structure is taken from source text on the local machine, in the same offline manner as other supported languages. Installing a Scala compiler, or depending on an IDE's compiled index, is out of scope.
- Both common surface styles are in scope: brace syntax used by Scala 2 and Scala 3, and Scala 3 significant indentation. Macro expansion is out of scope. A file that cannot be parsed at all contributes no code entities and does not abort the index. A partly understood file keeps the types, functions, methods, and constructors that were understood. An unrecognized construct in that file adds no entity.
- File mapping is `.scala` and `.sc`. `.sbt` is out of scope. Scala.js and Scala Native sources are in scope only as ordinary `.scala` or `.sc` text.
- Import, call, and parent links are best-effort inside the indexed project. External libraries do not gain placeholder entities. Guessed implicit or `given` resolution is out of scope; only relationships written in source are extracted.
- Graph entities are types, functions, methods, and constructors only. Named values, variables, type aliases, and given values are not entities. A given method and a named extension method are methods and are extracted. Anonymous functions and other unnamed constructs are omitted.
- Signature and excerpt rules match the existing contract for Python, JavaScript, TypeScript, and Dart: one flat parameter array. Scala adds a 1-based list number on each parameter and the `implicit` role. The role `implicit` covers both Scala 2 `implicit` parameter lists and Scala 3 `using` clauses. Nested parameter-list groups are not stored. Existing graphs that omit signature fields stay valid.
- Scala reuses the existing entity kinds: class, function, and method. A type's Scala form is a label on the class-kind entity (`class`, `case class`, `trait`, `object`, or `enum`), not a new entity kind. Constructors stay method-kind entities.
- Class, trait, object, and enum signatures are declaration text. Structured value parameters belong to constructors, including case-class and enum-case constructors.
- All new Scala links in this feature are extracted from source. Inferred relationships, including the existing implements relationship, stay out of scope.
- Default excerpt limits remain 40 lines and 2KB. The existing off switch, tighter caps, and secret-path exclusion apply unchanged.
- Docs, PDF, image, audio, video, and query behavior are unchanged except that explain, path, query, and summary must tolerate Scala entities.
- Slash-command and MCP hosting behavior are unchanged except that they keep using this same graph.
