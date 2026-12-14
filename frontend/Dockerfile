# Build and test image for the SCSS source tree (module 400, decision 400.3).
# Built with the repository root as context so both build and test targets share
# exact pinned Node, Sass, and PostCSS versions.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#decisions
FROM node:24.21.0-slim AS base

WORKDIR /repo/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/scss ./scss

FROM base AS build
CMD ["npm", "run", "build:css"]

FROM base AS test
COPY reference/theme.css /repo/reference/theme.css
COPY frontend/tests ./tests
CMD ["sh", "-c", "npm run build:css && node --test tests/acceptance/test-i31-module-400-scss.test.mjs"]
