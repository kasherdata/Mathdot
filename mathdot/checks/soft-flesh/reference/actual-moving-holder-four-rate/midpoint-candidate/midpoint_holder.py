"""Test-only fixed-holder implicit midpoint candidate; no native claim.
No modification to the pinned backward-Euler Holder, material or cap.
"""
from free_holder import *

class MidpointHolder(Holder):
    def midpoint_evaluate(self, z, x, v, a, h, bb, tangent):
        p = self.p
        q = z.reshape(p.X.shape)
        dx = q - x
        qm = x + .5 * dx
        for state in (q, qm):
            bad = self.feasible(state, bb)
            if bad is not None:
                return None, bad
            F, J = p.kinematics(state)
            if not np.all(np.isfinite(F)) or not np.all(np.isfinite(J)):
                return None, "nonfinite kinematics"
            if np.min(J) <= .05:
                return None, "tet Jacobian trial"
        e = p.elastic(qm, "nh", tangent)
        if e is None:
            return None, "midpoint NH refusal"
        _, gnh, _, Knh = e
        F0, _ = p.kinematics(x)
        F1, _ = p.kinematics(q)
        Fm, _ = p.kinematics(qm)
        dB = dev(F1.transpose(0, 2, 1) @ F1) - dev(F0.transpose(0, 2, 1) @ F0)
        P = self.eta / h * (Fm @ dB)
        gl = np.einsum("tiA,taA,t->tai", P, p.G, p.vol, optimize=True)
        gmat = np.zeros(p.ndof)
        np.add.at(gmat, p.ix.ravel(), gl.ravel())
        r = (
            2 * p.md / h**2 * (dx - h*v).ravel()
            + gnh
            + self.Ka @ (qm - p.X - a).ravel()
            + TAU / h * (self.Ka @ dx.ravel())
            + gmat
        )
        if not np.all(np.isfinite(r)):
            return None, "nonfinite residual"
        H = None
        if tangent:
            # dP_iA/dF1_jB: generally NONSYMMETRIC.
            cross = Fm @ F1.transpose(0, 2, 1)
            C = self.eta / h * (
                .5*np.einsum("ij,tBA->tiAjB", p.I, dB)
                + np.einsum("tiB,tjA->tiAjB", Fm, F1)
                + np.einsum("AB,tij->tiAjB", p.I, cross)
                - (2./3.)*np.einsum("tiA,tjB->tiAjB", Fm, F1)
            )
            hl = np.einsum("taA,tiAjB,tbB,t->taibj", p.G, C, p.G, p.vol, optimize=True).reshape(-1)
            Kmat = sparse.coo_matrix((hl, (p.row, p.col)), shape=(p.ndof, p.ndof)).tocsc()
            H = sparse.diags(2*p.md/h**2, format="csc") + .5*Knh + (.5 + TAU/h)*self.Ka + Kmat
            if not np.all(np.isfinite(H.data)):
                return None, "nonfinite midpoint tangent"
        return (r, H), None

    def midpoint_work(self, x, v, q, vv, a, h):
        p = self.p
        dx = q - x
        qm = x + .5*dx
        F0, _ = p.kinematics(x)
        F1, _ = p.kinematics(q)
        Fm, _ = p.kinematics(qm)
        dF = np.einsum("tai,taA->tiA", dx[p.t], p.G, optimize=True)
        dB = dev(F1.transpose(0, 2, 1) @ F1) - dev(F0.transpose(0, 2, 1) @ F0)
        need(mx(F1 - F0 - dF) <= AFFINE, "represented gradient increment", q)
        need(mx(Fm - .5*(F0+F1)) <= AFFINE, "represented midpoint gradient", q)
        need(mx(dB - dev(Fm.transpose(0, 2, 1) @ dF + dF.transpose(0, 2, 1) @ Fm)) <= AFFINE,
             "represented material secant", q)
        need(np.all(vv[p.cap, 2] == 0), "fixed cap normal velocity", q)
        need(np.all(dx[p.cap, 2] == 0), "fixed cap normal motion", q)
        E0 = p.elastic(x, "nh", False)
        E1 = p.elastic(q, "nh", False)
        Em = p.elastic(qm, "nh", False)
        need(E0 is not None and E1 is not None and Em is not None, "work NH refusal", q)
        d0 = (x-p.X-a).ravel()
        d1 = (q-p.X-a).ravel()
        dm = (qm-p.X-a).ravel()
        gI = p.md/h * (vv-v).ravel()
        gNH = Em[1]
        gCap = self.Ka @ dm
        gIf = TAU/h * (self.Ka @ dx.ravel())
        P = self.eta/h * (Fm @ dB)
        gl = np.einsum("tiA,taA,t->tai", P, p.G, p.vol, optimize=True)
        gMat = np.zeros(p.ndof)
        np.add.at(gMat, p.ix.ravel(), gl.ravel())
        r = gI + gNH + gCap + gIf + gMat
        residual = mx(r[p.free])
        need(residual < self.tol, "independent stationarity", q)
        dK = .5*dot(p.md, vv.ravel()**2-v.ravel()**2)
        dCap = .5*(dot(d1, self.Ka@d1)-dot(d0, self.Ka@d0))
        dNH = float(E1[0])-float(E0[0])
        DIf = TAU/h * dot(dx, self.Ka@dx.ravel())
        DMat = self.eta/(2*h) * matrix_work(p, dB, dB)
        RNH = dot(gNH, dx)-dNH
        Wres = dot(r, dx)
        Wbound = residual*total(np.abs(dx.ravel()[p.free]))
        need(DIf >= 0 and DMat >= 0, "negative physical dissipation", q)
        need(abs(Wres) <= Wbound+ABS_WORK+REL*Wbound, "residual work bound", q)
        checks = {
            "inertia": close(dot(gI, dx), dK, ABS_WORK, "midpoint inertia"),
            "cap": close(dot(gCap, dx), dCap, ABS_WORK, "midpoint cap"),
            "interface": close(dot(gIf, dx), DIf, ABS_WORK, "midpoint interface"),
            "material_nodal": close(dot(gMat, dx), matrix_work(p, P, dF), ABS_WORK, "midpoint material nodal"),
            "material_physical": close(matrix_work(p, P, dF), DMat, ABS_WORK, "midpoint material physical"),
        }
        dE = dK+dCap+dNH
        closure = dE+DIf+DMat+RNH-Wres
        checks["closure"] = close(closure, 0.0, ABS_WORK, "midpoint closure")
        return dict(
            stored_change_J=dE, kinetic_change_J=dK, cap_change_J=dCap,
            NH_change_J=dNH, interface_physical_work_J=DIf,
            material_nominal_work_J=DMat, NH_endpoint_remainder_J=RNH,
            inertia_endpoint_remainder_J=0., cap_endpoint_remainder_J=0.,
            material_signed_remainder_J=0., holder_actuator_work_J=0.,
            residual_work_J=Wres, residual_work_bound_J=Wbound,
            independent_residual_N=residual, closure_J=closure, identity_errors_J=checks
        )

    def step(self, x, v, a0, a1, h):
        p = self.p
        need(same_bytes(a0, a1) and np.all(a0 == 0), "fixed zero holder required")
        bb = self.bounds(a1)
        u = x.ravel().copy()
        evals = backtracks = accepted_trials = 0
        for it in range(40):
            result, bad = self.midpoint_evaluate(u, x, v, a1, h, bb, True)
            evals += 1
            need(result is not None, str(bad), u.reshape(p.X.shape))
            r, H = result
            rf = r[p.free]
            residual = mx(rf)
            if residual < self.tol:
                q = u.reshape(p.X.shape).copy()
                qm = x+.5*(q-x)
                vv = 2*(q-x)/h-v
                try:
                    geom = self.geometry(q, a1, bb)
                    mid_geom = self.geometry(qm, a1, bb)
                    work = self.midpoint_work(x, v, q, vv, a1, h)
                    close(residual, work["independent_residual_N"], ABS_FORCE, "independent stationarity")
                except Refusal as ex:
                    if ex.candidate is None:
                        ex.candidate = q.copy()
                    raise
                return q, vv, dict(iterations=it,evaluations=evals,backtracks=backtracks,
                    accepted_trials=accepted_trials,stationarity_N=residual,complementarity_J=0.,
                    midpoint_geometry=mid_geom,interior_no_bound_reaction=True, **geom, **work)
            Hf = H[p.free,:][:,p.free]
            delta = np.zeros(p.ndof)
            delta[p.free] = spsolve(Hf, -rf)
            need(np.all(np.isfinite(delta)), "nonfinite midpoint Newton direction", u.reshape(p.X.shape))
            Jd = Hf @ delta[p.free]
            need(mx(Jd+rf) <= 1e-8*max(mx(rf), 1e-12), "midpoint linear residual", u.reshape(p.X.shape))
            merit = .5*dot(rf, rf)
            gmerit = Hf.T @ rf
            need(dot(gmerit, delta[p.free]) < 0, "no midpoint merit descent", u.reshape(p.X.shape))
            accepted = False
            alpha = 1.
            for ls in range(35):
                z = u+alpha*delta
                result, bad = self.midpoint_evaluate(z, x, v, a1, h, bb, False)
                evals += 1
                actual_direction = dot(gmerit, (z-u)[p.free])
                if result is not None and actual_direction < 0:
                    rt = result[0][p.free]
                    if .5*dot(rt, rt) <= merit+1e-4*actual_direction:
                        u = z
                        backtracks += ls
                        accepted_trials += 1
                        accepted = True
                        break
                alpha *= .5
            need(accepted, "midpoint line search refused: "+str(bad), u.reshape(p.X.shape))
        raise Refusal("midpoint Newton iteration cap exhausted", u.reshape(p.X.shape))
