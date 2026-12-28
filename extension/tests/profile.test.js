import assert from "node:assert/strict";
import { test } from "node:test";

import { cleanBody } from "../profile.js";

test("the file of the twin is checked before it is used", () => {
  const file = { department: "men", chest: { value: 97.93, error: 3.6, measured: false }, waist: { value: 84, error: 0, measured: true } };
  assert.deepEqual(cleanBody(file), {
    department: "men", chest: { value: 97.9, error: 3.6, measured: false }, waist: { value: 84, error: 1.5, measured: true },
  });
  assert.deepEqual(cleanBody({ department: "<b>", chest: { value: "98" } }), { department: "", chest: { value: 98, error: 1.5, measured: true } });
  assert.equal(cleanBody({ chest: { value: 9 }, waist: null }), null);
  assert.equal(cleanBody(undefined), null);
  assert.equal(cleanBody([]), null);
});
