cd /home/claude/yeni; rm -f p*.mp4 bitti; 
is(){ for k in "$@"; do python3 film.py ciz $((k*205)) $(( (k+1)*205<1636 ? (k+1)*205 : 1636 )) p$k.mp4 || echo HATA $k; done; }
is 0 1 2 3 & is 4 5 6 7 & wait; touch bitti
