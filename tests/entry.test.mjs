// @vitest-environment jsdom
import {test,expect,vi} from 'vitest';
test('entry mounts application on root',async()=>{document.body.innerHTML='<div id="root"></div>';vi.stubGlobal('scrollTo',()=>{});await import('../apps/web/src/main.tsx');await vi.waitFor(()=>expect(document.querySelector('h1')).not.toBeNull());vi.unstubAllGlobals()});
