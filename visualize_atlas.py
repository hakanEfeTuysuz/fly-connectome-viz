from atlas_plot import load_atlas, build_atlas_figure

neurons, edges = load_atlas()
fig = build_atlas_figure(neurons, edges)
fig.write_html('brain_atlas.html')
fig.show()
