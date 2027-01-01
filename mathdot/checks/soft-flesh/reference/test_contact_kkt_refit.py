import numpy as np
from contact_kkt_refit import refit
def test():
    r=refit(np.array([0.,0.]),np.array([3.,4.]),np.eye(2),np.zeros(2),[(None,None)]*2)
    assert r['stationarity_inf']<1e-12,r
    r=refit(np.array([0.]),np.array([-2.]),np.array([[1.]]),np.zeros(1),[(None,None)])
    assert abs(r['stationarity_inf']-2)<1e-12,r
    r=refit(np.array([1.]),np.array([3.]),np.array([[1.]]),np.array([.1]),[(None,None)])
    assert abs(r['stationarity_inf']-3)<1e-12,r
    r=refit(np.array([0.,1.,2.]),np.array([3.,-4.,100.]),np.empty((0,3)),np.empty(0),[(0,None),(None,1),(2,2)])
    assert r['stationarity_inf']<1e-12,r
    assert refit(np.array([0.]),np.array([1.]),np.ones((1,1)),np.array([-2e-8]),[(None,None)]) is None
    print('5 analytic fixed-state controls pass')
if __name__=='__main__':test()
