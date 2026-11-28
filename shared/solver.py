def solve(model,log):
    sol=model.m.solve(log_output=log)
    d=model.m.solve_details
    return sol,dict(status=d.status,code=d.status_code,seconds=d.time,nodes=d.nb_nodes_processed,
                    bound=d.best_bound,gap=d.mip_relative_gap)


