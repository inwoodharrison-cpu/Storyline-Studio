// Goals in everyday words. The studio keeps its own names underneath.
const GOALS={reference_room:'Collect ten things to learn from',story_room:'Finish your first storyboard',first_cut:'Film your first video',first_review:'Approve your first video',first_schedule:'Schedule a post from a connected account',first_publish:'Post from a connected account',views_10000:'10,000 views on one video',views_50000:'50,000 views on one video'};
export const goal=q=>GOALS[q.id]||q.label;
