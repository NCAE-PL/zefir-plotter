import networkx as nx
from matplotlib import pyplot as plt
import plotly.graph_objects as go

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class FlowPlot(SingleGraphJobInterface):

    def generate_graph(self):
        flow = self.engine.line_params.get_flow(is_hours_resolution=True)

        for year in [16]:
            for hour in [29]:

                fig, ax = plt.subplots(figsize=(50, 50))
                G = nx.DiGraph()

                node_sizes = {}

                # add all busses to the graph
                for bus in self.engine.network.buses.keys():
                    node_name = "\n".join(bus.split("__"))
                    # G.add_node(node_name)

                    if "\n" in node_name:
                        node_sizes[node_name] = 10000
                    else:
                        node_sizes[node_name] = 30000

                # add all aggregates to the graph
                for aggregate in self.engine.network.aggregated_consumers.keys():
                    G.add_node(aggregate)
                    node_sizes[aggregate] = 20000

                total_flow_per_aggr = {}

                for key, value in flow.items():
                    bus_from, bus_to = key.split(" -> ")
                    bus_from = "\n".join(bus_from.split("__"))
                    bus_to = "\n".join(bus_to.split("__"))

                    to_aggr = bus_to.split("\n")[0] if "\n" in bus_to else None
                    from_aggr = bus_from.split("\n")[0] if "\n" in bus_from else None

                    value.reset_index(inplace=True)
                    flow = (
                        value.loc[
                            (value["Year"] == year) & (value["Hour"] == hour),
                            "Total energy volume",
                        ].values[0]
                        * self.power_scale
                    )

                    if to_aggr:
                        G.add_edge(to_aggr, bus_to, weight=flow)
                        if to_aggr not in total_flow_per_aggr:
                            total_flow_per_aggr[(bus_from, to_aggr)] = 0
                        total_flow_per_aggr[(bus_from, to_aggr)] += flow
                    if from_aggr:
                        G.add_edge(bus_from, from_aggr, weight=flow)
                        if from_aggr not in total_flow_per_aggr:
                            total_flow_per_aggr[(from_aggr, bus_to)] = 0
                        total_flow_per_aggr[(from_aggr, bus_to)] += flow

                for key, value in total_flow_per_aggr.items():
                    G.add_edge(key[0], key[1], weight=value)

                pos = nx.generators.balanced_tree(10, 5)
                # pos = nx.spring_layout(G, pos=pos, seed=42)

                fixed_positions = {
                    node_name: (i * 30, 10)
                    for i, node_name in enumerate(
                        [
                            node_name
                            for node_name, node_size in node_sizes.items()
                            if node_size == 30000
                        ]
                    )
                } | {
                    node_name: (i * 20, 0)
                    for i, node_name in enumerate(
                        [
                            node_name
                            for node_name, node_size in node_sizes.items()
                            if node_size == 20000
                        ]
                    )
                }

                random_positions = {
                    node_name: (i * 2, -10)
                    for i, node_name in enumerate(
                        [
                            node_name
                            for node_name, node_size in node_sizes.items()
                            if node_size == 10000
                        ]
                    )
                }

                pos = nx.spring_layout(
                    G,
                    k=15,
                    pos=fixed_positions | random_positions,
                    fixed=list(fixed_positions.keys()) + list(random_positions.keys()),
                    weight=None,
                )

                labels = {(u, v): d["weight"] for u, v, d in G.edges(data=True)}

                nx.draw_networkx(
                    G,
                    pos,
                    connectionstyle="arc3,rad=0.1",
                    width=2,
                    ax=ax,
                    node_size=[node_sizes[n] for n in G.nodes()],
                    node_color="lightblue",
                    edge_color="grey",
                    arrows=True,
                    arrowstyle="->",
                    arrowsize=20,
                    font_size=8,
                    font_family="sans-serif",
                    with_labels=True,
                )

                nx.draw_networkx_edge_labels(
                    G,
                    pos,
                    edge_labels=labels,
                    font_size=8,
                    font_family="sans-serif",
                    connectionstyle="arc3,rad=0.1",
                )

                fig.savefig(
                    self.path / f"{year + self.base_year}_{hour}.png",
                    dpi=self.config["dpi"],
                )

                plt.close(fig)

    def generate_plots(self):
        self.generate_graph()
        # self.generate_sankey()