class APIResponse:
    @staticmethod
    def success(data=None, message='操作成功', code=200):
        return {
            'code': code,
            'message': message,
            'data': data,
            'success': True
        }
    
    @staticmethod
    def error(message='操作失败', code=400, errors=None):
        response = {
            'code': code,
            'message': message,
            'success': False
        }
        if errors:
            response['errors'] = errors
        return response
    
    @staticmethod
    def paginate(data, page, page_size, total):
        return {
            'code': 200,
            'message': '操作成功',
            'success': True,
            'data': {
                'items': data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total,
                    'total_pages': (total + page_size - 1) // page_size
                }
            }
        }
