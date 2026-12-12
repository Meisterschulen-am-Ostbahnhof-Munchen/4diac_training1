#!/usr/bin/perl
# Vergleicht die Uebungen aus test_B mit ihren AX-Gegenstuecken in test_AX
# (<Name>.SUB <-> <Name>_AX.SUB) und listet, welche AX-Uebungen noch nicht
# an den AX-Stil (Adapter-Verbindungen) angepasst sind.
#
# Aufruf: perl CompareUebungen_B_AX.pl [B-Uebungen-Ordner] [AX-Uebungen-Ordner]
# Ohne Argumente: ../../test_B/Uebungen und ../Uebungen relativ zum Skript.
#
# Ignoriert beim Vergleich: Uebungsname (_AX-Suffix), Identification,
# VersionInfo, Leerzeichen. Kategorie 2 ignoriert zusaetzlich Koordinaten
# und Kommentare.
use strict; use File::Find; use File::Basename; use FindBin;
my $B  = $ARGV[0] // "$FindBin::Bin/../../test_B/Uebungen";
my $AX = $ARGV[1] // "$FindBin::Bin/../Uebungen";
my(%fb,%fa);
find(sub{ $fb{substr($File::Find::name,length($B)+1)}=$File::Find::name if /\.SUB$/},$B);
find(sub{ $fa{substr($File::Find::name,length($AX)+1)}=$File::Find::name if /\.SUB$/},$AX);
sub rd{local $/;open my $f,'<',shift or die;<$f>}
sub norm{my($t,$n)=@_; $t=~s/\b\Q$n\E(_AX)?\b/X/g; $t=~s/<Identification[^>]*\/>|<VersionInfo[^>]*\/>//g; $t=~s/\s+/ /g; $t}
sub n2{my $t=shift; $t=~s/\s(x|y|dx1|dx2|dy)="[^"]*"//g; $t=~s/Comment="[^"]*"//g; $t}
my(@same,@sim,@noad,@miss); my $ok=0;
for my $rel (sort keys %fb){ my $n=basename($rel,'.SUB'); my $d=dirname($rel); $d=$d eq '.'?'':"$d/";
  my $c="$d${n}_AX.SUB"; unless($fa{$c}){push @miss,$rel; next}
  my $ta=rd($fa{$c}); my($nb,$na)=(norm(rd($fb{$rel}),$n),norm($ta,$n));
  if($nb eq $na){push @same,"$rel -> $c"} elsif(n2($nb) eq n2($na)){push @sim,"$rel -> $c"}
  elsif($ta!~/AdapterConnections/){push @noad,"$rel -> $c"} else {$ok++}}
print "IDENTISCH (".@same."):\n"; print "  $_\n" for @same;
print "NUR Layout/Kommentar anders (".@sim."):\n"; print "  $_\n" for @sim;
print "ANDERS, aber AX ohne AdapterConnections (".@noad."):\n"; print "  $_\n" for @noad;
print "ANGEPASST: $ok\nKEIN AX-Gegenstueck (".@miss."):\n"; print "  $_\n" for @miss;
