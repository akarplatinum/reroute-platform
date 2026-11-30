const signature=v=>JSON.stringify(v);
const initial=(state,id)=>state.videoReviews?.[id]||{status:'Draft',note:''};
export function approveVideo(state,video){return {...state,videoReviews:{...state.videoReviews,[video.id]:{...initial(state,video.id),status:'Approved',approvedAt:new Date().toISOString(),signature:signature(video)}}};}
export function updateVideoNote(state,id,note){const old=initial(state,id);return {...state,videoReviews:{...state.videoReviews,[id]:{...old,note,status:old.note!==note&&old.status==='Approved'?'Needs revision':old.status}}};}
export function updateShotNote(state,videoId,shotId,text){const old=initial(state,videoId);return {...state,shotNotes:{...state.shotNotes,[shotId]:text},videoReviews:{...state.videoReviews,[videoId]:{...old,status:state.shotNotes?.[shotId]!==text&&old.status==='Approved'?'Needs revision':old.status}}};}
export function reconcileApprovals(state,videos){let next=state;for(const v of videos){const old=initial(next,v.id);if(old.status==='Approved'&&old.signature!==signature(v))next={...next,videoReviews:{...next.videoReviews,[v.id]:{...old,status:'Needs revision'}}};}return next;}
