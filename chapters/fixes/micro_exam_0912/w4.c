#include <stdio.h>
#include <math.h>
int main(void) {
    double dv = 3.3 / 4096;
    printf("dV=%.4f mV code=%d back=%.5f err=%.4f mV used=%.1f\n", dv*1e3, (int)floor(1.2/dv), floor(1.2/dv)*dv, dv/2*1e3, 1.1/3.3*4096);
    printf("dv11=%.4f mV\n", 1.1/4096*1e3);
    printf("uart100=%.2f ms\n", 100*10/9600.0*1e3);
    printf("8E1 frame=%.2f us chars/s=%.1f\n", 11/115200.0*1e6, 115200/11.0);
    double u = 16e6/(16*115200.0) - 1; printf("UBRR=%.3f actual8=%.1f err=%.2f%% actual7=%.1f err=%.2f%%\n", u, 16e6/(16*9.0), (16e6/(16*9.0)/115200-1)*100, 16e6/(16*8.0), (16e6/(16*8.0)/115200-1)*100);
    int raw = 1241; float v = raw * 3.3f / 4096; printf("raw1241 v=%.3f  10bit=%d thr=%d\n", v, raw >> 2, 1500 >> 2);
    printf("leg T=%.1f ms f=%.1f Hz\n", 0.03/1.5*1e3, 1.5/0.03);
    printf("p5: %.3f %.3f %.3f\n", 2048*3.3/4096, 909*3.3/4096, 4095*3.3/4096);
    int r2 = 1024; printf("Pot=%d (%.1f%%)\r\n", r2, r2*100.0/4095);
    printf("27chars=%.3f ms\n", 270/115200.0*1e3);
    return 0;
}
