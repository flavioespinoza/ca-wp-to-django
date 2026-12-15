import test from "node:test";
import assert from "node:assert/strict";
import { formatListQuery, parseListParams } from "../../src/utils/list-params.ts";

const ALLOWED = new Set(["insurance", "telecom", "finance"]);

test("parseListParams strips unknown industry, invalid ordering, and non-positive page", () => {
  const { params, dirty } = parseListParams("?ordering=name&industry=no-such&page=0", ALLOWED);
  assert.equal(dirty, true);
  assert.deepEqual(params, { industries: [], ordering: "-average_rating", page: 1 });
  assert.equal(formatListQuery(params), "");
});

test("parseListParams preserves valid repeatable industries, ordering, and page", () => {
  const { params, dirty } = parseListParams("?industry=telecom&industry=finance&ordering=-review_count&page=2", ALLOWED);
  assert.equal(dirty, false);
  assert.deepEqual(params, { industries: ["telecom", "finance"], ordering: "-review_count", page: 2 });
  assert.equal(formatListQuery(params), "?industry=telecom&industry=finance&ordering=-review_count&page=2");
});

test("formatListQuery includes default ordering and page=1 only when includeDefaultsForApi is true", () => {
  const params = { industries: ["insurance"], ordering: "-average_rating", page: 1 };
  assert.equal(formatListQuery(params, false), "?industry=insurance");
  assert.equal(formatListQuery(params, true), "?industry=insurance&ordering=-average_rating&page=1");
});
