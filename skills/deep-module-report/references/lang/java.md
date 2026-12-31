# Java / Spring Boot module

Read this when the project is Java (see the Language modules table in SKILL.md).

Deep module thinking applies to Java multi-module Maven/Gradle projects and Spring Boot applications, with a few adjustments:

- **Framework layer names are not the vocabulary being replaced.** `@Service`, `@Component`, `@Repository`, `@Controller`, `@RestController`, and `@Configuration` are Spring stereotypes and layer names. They do not conflict with the deep-module concept: a deep module can be a `@Service` with a small public interface hiding many collaborators. Keep those annotations and class names unless the refactor itself justifies changing them; don't rename `*Service`/`*Component` classes just to match the architecture prose.
- **Look for shallow Spring layers**: pass-through `@Service` classes that only delegate to a mapper/repository, controller-to-service DTO ping-pong, single-implementation interfaces that add no seam, and `common`/`util` modules that every module reaches into.
- **Multi-module boundaries**: check Maven/Gradle module dependencies, shared `api`/`common` modules, and Spring Boot starters; a deep module often cuts across several shallow modules or collapses an internal module into one package.
- **Seams and tests**: `@Transactional` boundaries, Spring events, and `@SpringBootTest` vs slice tests (`@WebMvcTest`, `@DataJpaTest`) are natural seams. Prefer testing through a module's public interface rather than mocking every internal collaborator.
