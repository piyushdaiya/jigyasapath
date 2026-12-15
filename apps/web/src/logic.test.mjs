const {test}=process.env.VITEST?await import('vitest'):await import('node:test'); import assert from 'node:assert/strict';
import {acceleration,validateQuestion,checkAnswer,progress,route,readPreference,lesson,bilingual} from './logic.ts';
test('deterministic math and bounds',()=>{assert.equal(acceleration(10,2),5);assert.equal(acceleration(-2,4),-.5);for(const pair of [[1,0],[NaN,2],[1001,2],[1,1001]])assert.throws(()=>acceleration(...pair));});
test('bilingual lessons',()=>{for(const lang of ['mr','hi'])for(const topic of ['linear','motion']){assert.ok(lesson(lang,topic).body);assert.equal(lesson(lang,topic).terms.length,3)} assert.notEqual(bilingual('mr','a','b'),bilingual('hi','a','b'));});
test('question checks',()=>{assert.equal(validateQuestion(' प्रश्न '),'प्रश्न');for(const q of ['', '   ', 'x'.repeat(1001)])assert.throws(()=>validateQuestion(q));});
test('navigation and practice',()=>{assert.equal(route('#/learn'),'learn');assert.equal(route('#bad'),'home');assert.equal(readPreference('hi'),'hi');assert.equal(readPreference('bad'),'mr');assert.equal(progress(['motion','motion']),50);assert.equal(progress(['linear','motion']),100);assert.equal(checkAnswer('motion','5'),true);assert.equal(checkAnswer('linear','4'),true);assert.equal(checkAnswer('linear',''),false);assert.equal(checkAnswer('motion','4'),false);});

test("decimal and Devanagari answers",()=>{assert.equal(checkAnswer("motion","५"),true);assert.equal(checkAnswer("motion","5.0"),true);for(const x of ["0x5","5e0"," ","-5","NaN"])assert.equal(checkAnswer("motion",x),false)});
