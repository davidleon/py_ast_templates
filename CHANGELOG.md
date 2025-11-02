# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-11-02

### Added
- Initial release of py_ast_templates
- AST template system with `@ast_template` decorator
- Macro system with hygiene support
- Code capture functionality
- Registry system for template management
- Context splicing capabilities
- Comprehensive test suite with 307 tests
- 78% test coverage
- Documentation files for all major components

### Fixed
- Resolved pytest warnings related to asyncio configuration
- Fixed incorrect test imports that were causing test collection failures
- Removed redundant skipped test
- Properly configured custom pytest markers

### Changed
- Improved package structure to conform to Python standards
- Updated pyproject.toml with proper build configuration
- Enhanced setup.cfg with pytest configuration
- Created comprehensive user-facing documentation