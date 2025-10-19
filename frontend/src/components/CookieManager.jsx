import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Textarea } from './ui/textarea';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Badge } from './ui/badge';
import { toast } from '../hooks/use-toast';
import { 
  Cookie, 
  Trash2, 
  Check, 
  Plus, 
  AlertCircle,
  CheckCircle,
  Clock
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

const CookieManager = () => {
  const [cookiesList, setCookiesList] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showAddForm, setShowAddForm] = useState(false);
  
  // Form state
  const [cookieName, setCookieName] = useState('');
  const [cookiesJson, setCookiesJson] = useState('');
  const [userAgent, setUserAgent] = useState('');

  // Load cookies on mount
  useEffect(() => {
    fetchCookies();
  }, []);

  const fetchCookies = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/cookies`);
      if (response.ok) {
        const data = await response.json();
        setCookiesList(data);
      }
    } catch (error) {
      console.error('Error fetching cookies:', error);
    }
  };

  const handleAddCookies = async () => {
    if (!cookieName.trim()) {
      toast({
        title: "Error",
        description: "Nama cookies harus diisi",
        variant: "destructive"
      });
      return;
    }

    if (!cookiesJson.trim()) {
      toast({
        title: "Error",
        description: "JSON cookies harus diisi",
        variant: "destructive"
      });
      return;
    }

    try {
      setLoading(true);
      
      // Parse cookies JSON
      let parsedCookies;
      try {
        parsedCookies = JSON.parse(cookiesJson);
      } catch (e) {
        toast({
          title: "Error",
          description: "Format JSON tidak valid. Pastikan cookies dalam format array JSON.",
          variant: "destructive"
        });
        return;
      }

      // Ensure it's an array
      if (!Array.isArray(parsedCookies)) {
        toast({
          title: "Error",
          description: "Cookies harus dalam format array JSON",
          variant: "destructive"
        });
        return;
      }

      const payload = {
        name: cookieName,
        cookies: parsedCookies,
        user_agent: userAgent || undefined
      };

      const response = await fetch(`${BACKEND_URL}/api/cookies`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });

      if (response.ok) {
        toast({
          title: "Berhasil",
          description: "Discord cookies berhasil disimpan"
        });
        
        // Reset form
        setCookieName('');
        setCookiesJson('');
        setUserAgent('');
        setShowAddForm(false);
        
        // Refresh list
        await fetchCookies();
      } else {
        const error = await response.json();
        toast({
          title: "Error",
          description: error.detail || "Gagal menyimpan cookies",
          variant: "destructive"
        });
      }
    } catch (error) {
      console.error('Error adding cookies:', error);
      toast({
        title: "Error",
        description: "Terjadi kesalahan saat menyimpan cookies",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const handleActivateCookies = async (cookiesId) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/cookies/${cookiesId}/activate`, {
        method: 'PUT'
      });

      if (response.ok) {
        toast({
          title: "Berhasil",
          description: "Cookies diaktifkan untuk auto-login"
        });
        await fetchCookies();
      } else {
        toast({
          title: "Error",
          description: "Gagal mengaktifkan cookies",
          variant: "destructive"
        });
      }
    } catch (error) {
      console.error('Error activating cookies:', error);
      toast({
        title: "Error",
        description: "Terjadi kesalahan",
        variant: "destructive"
      });
    }
  };

  const handleDeleteCookies = async (cookiesId) => {
    if (!window.confirm('Hapus cookies ini?')) {
      return;
    }

    try {
      const response = await fetch(`${BACKEND_URL}/api/cookies/${cookiesId}`, {
        method: 'DELETE'
      });

      if (response.ok) {
        toast({
          title: "Berhasil",
          description: "Cookies berhasil dihapus"
        });
        await fetchCookies();
      } else {
        toast({
          title: "Error",
          description: "Gagal menghapus cookies",
          variant: "destructive"
        });
      }
    } catch (error) {
      console.error('Error deleting cookies:', error);
      toast({
        title: "Error",
        description: "Terjadi kesalahan",
        variant: "destructive"
      });
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleString('id-ID');
  };

  return (
    <Card className="bg-slate-800 border-slate-700">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-white flex items-center gap-2">
              <Cookie className="w-5 h-5" />
              Cookie Manager
            </CardTitle>
            <CardDescription className="text-slate-400">
              Kelola Discord cookies untuk auto-login
            </CardDescription>
          </div>
          <Button 
            onClick={() => setShowAddForm(!showAddForm)}
            className="bg-purple-600 hover:bg-purple-700"
          >
            <Plus className="w-4 h-4 mr-2" />
            {showAddForm ? 'Batal' : 'Tambah Cookies'}
          </Button>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Add Form */}
        {showAddForm && (
          <div className="bg-slate-900 p-4 rounded-lg space-y-4 border border-slate-700">
            <div className="space-y-2">
              <Label htmlFor="cookie-name" className="text-white">Nama Cookies</Label>
              <Input
                id="cookie-name"
                value={cookieName}
                onChange={(e) => setCookieName(e.target.value)}
                placeholder="Contoh: My Discord Account"
                className="bg-slate-800 border-slate-700 text-white"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cookies-json" className="text-white">
                Cookies JSON
                <span className="text-slate-400 text-sm ml-2">
                  (Export dari browser extension: EditThisCookie, Cookie Editor)
                </span>
              </Label>
              <Textarea
                id="cookies-json"
                value={cookiesJson}
                onChange={(e) => setCookiesJson(e.target.value)}
                placeholder='[{"name":"token","value":"...","domain":".discord.com",...}]'
                rows={8}
                className="bg-slate-800 border-slate-700 text-white font-mono text-xs"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="user-agent" className="text-white">
                User Agent (Opsional)
              </Label>
              <Input
                id="user-agent"
                value={userAgent}
                onChange={(e) => setUserAgent(e.target.value)}
                placeholder="Mozilla/5.0..."
                className="bg-slate-800 border-slate-700 text-white text-xs"
              />
            </div>

            <div className="flex gap-2">
              <Button 
                onClick={handleAddCookies}
                disabled={loading}
                className="bg-green-600 hover:bg-green-700"
              >
                {loading ? 'Menyimpan...' : 'Simpan Cookies'}
              </Button>
              <Button 
                onClick={() => {
                  setShowAddForm(false);
                  setCookieName('');
                  setCookiesJson('');
                  setUserAgent('');
                }}
                variant="outline"
                className="border-slate-600 text-white hover:bg-slate-700"
              >
                Batal
              </Button>
            </div>
          </div>
        )}

        {/* Info Alert */}
        <div className="bg-blue-900/30 border border-blue-700 rounded-lg p-3 flex gap-2">
          <AlertCircle className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-300">
            <p className="font-semibold mb-1">Cara mendapatkan Discord cookies:</p>
            <ol className="list-decimal list-inside space-y-1 text-blue-200">
              <li>Install browser extension: <strong>EditThisCookie</strong> atau <strong>Cookie Editor</strong></li>
              <li>Login ke Discord di browser</li>
              <li>Buka extension dan export cookies sebagai JSON</li>
              <li>Copy paste JSON cookies ke form di atas</li>
              <li>Aktifkan cookies untuk auto-login</li>
            </ol>
          </div>
        </div>

        {/* Cookies List */}
        <div className="space-y-2">
          <h3 className="text-white font-semibold">Saved Cookies</h3>
          
          {cookiesList.length === 0 ? (
            <div className="text-center py-8 text-slate-400">
              Belum ada cookies tersimpan
            </div>
          ) : (
            <div className="space-y-2">
              {cookiesList.map((cookies) => (
                <div 
                  key={cookies.id}
                  className={`bg-slate-900 p-4 rounded-lg border ${
                    cookies.is_active ? 'border-green-500' : 'border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <h4 className="text-white font-semibold">{cookies.name}</h4>
                        {cookies.is_active && (
                          <Badge className="bg-green-600 text-white">
                            <CheckCircle className="w-3 h-3 mr-1" />
                            Active
                          </Badge>
                        )}
                      </div>
                      
                      <div className="space-y-1 text-sm text-slate-400">
                        <div className="flex items-center gap-2">
                          <Clock className="w-3 h-3" />
                          <span>Dibuat: {formatDate(cookies.created_at)}</span>
                        </div>
                        {cookies.last_used_at && (
                          <div className="flex items-center gap-2">
                            <Check className="w-3 h-3" />
                            <span>Terakhir digunakan: {formatDate(cookies.last_used_at)}</span>
                          </div>
                        )}
                        <div className="text-slate-500 text-xs">
                          {cookies.cookies.length} cookies
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex gap-2">
                      {!cookies.is_active && (
                        <Button
                          onClick={() => handleActivateCookies(cookies.id)}
                          size="sm"
                          className="bg-green-600 hover:bg-green-700"
                        >
                          Aktifkan
                        </Button>
                      )}
                      <Button
                        onClick={() => handleDeleteCookies(cookies.id)}
                        size="sm"
                        variant="destructive"
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default CookieManager;
