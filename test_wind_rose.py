from chart_plotter import ChartPlotter
import matplotlib
matplotlib.use('Agg')

plotter = ChartPlotter()

speeds = [3.5, 3.2, 2.8, 4.5, 5.2, 6.2, 2.5, 3.8, 5.5, 6.0, 4.2, 3.0, 2.8, 5.0, 3.5]
directions = [45, 60, 75, 180, 195, 225, 90, 165, 270, 285, 0, 315, 330, 135, 150]

print('Testing wind rose chart...')
try:
    fig, ax = plotter.create_wind_rose(speeds, directions)
    print('SUCCESS: Wind rose chart created!')
    print('Figure type:', type(fig))
    print('Axes type:', type(ax))
    
    patches = [p for p in ax.patches]
    print('Number of bars:', len(patches))
    
    fig.savefig('test_wind_rose.png', dpi=150, bbox_inches='tight')
    print('SUCCESS: Test image saved: test_wind_rose.png')
    
except Exception as e:
    print('ERROR:', e)
    import traceback
    traceback.print_exc()
