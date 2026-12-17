"use strict";
// The retained student app catches storage errors and continues in memory.
// Do not keep one student's practice progress visible to the next account.
Object.defineProperty(window,'localStorage',{configurable:false,get(){throw new Error('pilot_session_only');}});
window.addEventListener('pageshow',event=>{if(event.persisted)window.location.reload();});
